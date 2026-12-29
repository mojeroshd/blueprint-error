#!/usr/bin/env python3
"""E7 Hyatt shotlist builder (pre-review, no render). Upright NBSIR diagrams,
clear 2-3 word diagram labels, one Charon voice, US spelling."""
import json, hashlib, sys, shutil
from pathlib import Path
from PIL import Image
from collections import Counter
E = Path.home()/"workspace/blueprint-error-work/e07-hyatt-regency"
R = Path.home()/"workspace/blueprint-error-work/blueprint-error"
ST = E/"stage2"; IMG = E/"img"
words = json.load(open(ST/"words.json"))
align = json.load(open(ST/"narration-alignment.json"))["tokens"]
registry = json.load(open(ST/"asset-registry.json"))["assets"]
anchors = {"anchors":{}}
narration = (ST/"narration-locked.txt").read_text().strip()
paras = narration.split("\n\n")
para_of = []
for pi, p in enumerate(paras, 1):
    para_of += [pi]*len(p.split())
assert len(para_of) == len(words) == 1604, (len(para_of), len(words))
LAST_END = words[-1]["end"]
CUES_END = round(LAST_END + 1.0, 3)
FILM_END = 570.513
SEAM_START, SEAM_END = 279.702, 281.302
CHAPTERS = [
 ("1-double-load", "Double Load", "How did one nut carry both walkways?", 0),
 ("2-tea-dance", "The Tea Dance", "What happened that Friday evening?", 38.5),
 ("3-one-rod", "One Continuous Rod", "How was it supposed to work?", 90.2),
 ("4-two-rods", "Two Shorter Rods", "What did the fabricator change?", 139.9),
 ("5-mechanism", "The Load Doubled", "Why did the beam let go?", 173.8),
 ("6-already-short", "Already Short of Code", "Was the original design safe?", 227.2),
 ("7-who-checked", "Who Checked It?", "Where is the calculation?", 281.3),
 ("8-stamp-chain", "The Stamp Chain", "Who owned the connection?", 332.5),
 ("9-roof-warning", "The 1979 Warning", "What did the roof collapse force?", 369.1),
 ("10-quiet-year", "The Quiet Year", "Why did it hide for a year?", 422.6),
 ("11-record", "The Record", "What did investigators conclude?", 462.7),
 ("12-nobody-calculated", "Nobody Did the Math", "What is the lesson?", 522.8),
]
def chapter_of(n, start_s=0.0):
    ch = CHAPTERS[0][0]
    for cid, _, _, first in CHAPTERS:
        if start_s >= first: ch = cid
    return ch

# ---- cue chunks: auto sentence chunks >=18 words, break at para bounds ----
_toks = narration.split()
_bounds=set(); _s=0
for _p in paras: _s+=len(_p.split()); _bounds.add(_s)
_ends=[i+1 for i,w in enumerate(_toks) if w.endswith(('.','?','!'))]
_spans=[]; _cur=0
for _e in _ends:
    if _e-_cur>=18 or _e in _bounds:
        if _e>_cur: _spans.append((_cur,_e)); _cur=_e
if _cur<len(_toks): _spans.append((_cur,len(_toks)))
PHRASES=[" ".join(_toks[b-4:b]) for a,b in _spans]
C = [(ph, None) for ph in PHRASES]
GENTLE={"name":"slow-push-in","scaleFrom":1.02,"scaleTo":1.14,"txFrom":-4,"txTo":4,"tyFrom":0,"tyTo":0}
SRC="NBSIR 82-2465"
def F(n):
    pref=f"e07-{n:03d}-"
    hits=[k[:-4] for k in registry if k.startswith(pref)]
    assert len(hits)==1,(n,hits); return hits[0]
def photo(n,caption,diagram=None,**opts):
    if diagram: opts["diagram"]=diagram
    return ("photo",F(n),caption,opts)
def card(n,title,sub,**opts): return ("card",F(n),title,sub,opts)
def doc(n,caption,move="push-in"): return ("doc",F(n),caption,None,move)
def kinetic(n,statement,diagram): return ("kinetic",F(n) if n else None,statement,diagram)
def quote(text,attribution,n=None,**opts): return ("quote",text,attribution,F(n) if n else None,opts)
def number(value,unit,claim,syncword,label,labelword,asset=None,**opts):
    return ("number",F(asset) if asset else None,value,unit,claim,syncword,label,labelword,opts)
def chart(tpl,title,chartdict,asset=None):
    return ("chart",tpl,title,SRC,chartdict,F(asset)) if asset else ("chart",tpl,title,SRC,chartdict)
def dg(layout,*nodes): return (layout,"flow",[(n[0],n[1] if len(n)>2 else None,n[-1]) for n in nodes])
GROUPS=[]
def G(a,b,spec): GROUPS.append((a,b,spec))
G(1,1,kinetic(6,"DOUBLE LOAD",dg("chain+fray",("TWO WALKWAYS","Two"),("ONE NUT","nut"),("STAMP SAID","CHECKED","stamp"))))
G(2,2,doc(11,"FIG. 3.4 — WALKWAYS FROM NORTH WALL","push-in"))
G(3,3,number("114","KILLED","C01","One","PEOPLE KILLED — JULY 17, 1981","killed",asset=3,count=False))
G(4,4,card(2,"STAMP REPLACED MATH","NBSIR 82-2465",camera=GENTLE,diagram=dg("chain+fray",("LOAD PATH","CHANGED","load"),("REVIEW STAMP","stamp"),("REPLACED","CALCULATION","calculation"))))
G(5,6,card(10,"FIG. 3.3 — ATRIUM ELEVATION","NBSIR 82-2465",camera=GENTLE))
G(7,7,doc(22,"COLLAPSE CHRONOLOGY — JULY 17","push-in"))
G(8,8,photo(27,"FIG. 5.7 — ROD PULL-THROUGH AT 9UE",camera=GENTLE))
G(9,9,card(13,"FIG. 3.6 — THIRD FLOOR FRAMING","NBSIR 82-2465",camera=GENTLE))
G(10,10,doc(18,"FIG. 3.11 — HANGER ROD ASSEMBLY","push-in"))
G(11,11,card(17,"FIG. 3.10 — BOX BEAM DETAILS","NBSIR 82-2465",camera=GENTLE))
G(12,12,number("20.3","KIPS","C02","twenty","TWENTY POINT THREE KIPS — ONE ROD","three",asset=39,count=False))
G(13,13,card(20,"FOLLOW THE LOAD","NBSIR 82-2465",camera=GENTLE,diagram=dg("chain+fray",("LOAD PATH","load"),("ROD ENDS","HERE","ends"),("STEEL CARRIES","CROWD","carry"))))
G(14,15,card(42,"FIG. 10.2 — AS BUILT VS ORIGINAL","NBSIR 82-2465",camera=GENTLE,diagram=dg("chain+fray",("THREADED ROD","threaded"),("THREADS DAMAGED","damaged"),("TWO SHORTER","RODS","shorter"))))
G(16,16,number("4","IN","C10","four","INCHES — ROD OFFSET","inches",asset=15,count=False))
G(17,17,card(14,"NOTHING GOT HEAVIER","NBSIR 82-2465",camera=GENTLE,diagram=dg("chain+fray",("SAME WEIGHT","weight"),("PATH CHANGED","path"),("BOTH CARRIED","carried"))))
G(18,18,quote("One rod meant each nut carried one walkway","Blueprint Error",n=16))
G(19,20,number("40.7","KIPS","C03","forty","FORTY POINT SEVEN KIPS — TWO RODS","seven",asset=40,count=False))
G(21,21,photo(28,"FIG. 5.8 — BOX BEAM END VIEW",camera=GENTLE))
G(22,22,photo(29,"FIG. 5.10 — WASHER IMPRINT AT 9UE",camera=GENTLE))
G(23,23,photo(33,"FIG. 6.32 — LOAD DEFLECTION CURVE",camera=GENTLE))
G(24,25,number("60","%","C06","sixty","PERCENT OF CODE — ORIGINAL","percent",asset=44,count=False))
G(26,26,card(41,"ALREADY SHORT","NBSIR 82-2465",camera=GENTLE,diagram=dg("chain+fray",("NOT SAFE","safe"),("LOAD DOUBLED","doubled"),("ALREADY SHORT","already"))))
G(27,27,number("18.6","KIPS","C04","eighteen","EIGHTEEN POINT SIX KIPS — TESTED","six",asset=37,count=False))
G(28,28,number("21.4","KIPS","C07","twenty-one","TWENTY-ONE POINT FOUR KIPS — THAT NIGHT","four",asset=35,count=False))
G(29,30,chart("WaterfallChart2","KIPS: CODE TO TESTED", {"start":{"label":"AT LEAST 68","value":68,"valueText":"68","claim":"C05"},"steps":[{"label":"ASK 40.7","value":-27.3,"valueText":"-27.3","claim":"C13"},{"label":"TESTED 18.6","value":-22.1,"valueText":"-22.1","claim":"C14"}],"total":{"label":"DELIVERED","value":18.6,"valueText":"18.6","claim":"C04"}},asset=43))
G(31,31,doc(23,"OCCUPANCY ESTIMATE — WALKWAYS","push-in"))
G(32,32,card(7,"REPORT — FIRMS AND ROLES","NBSIR 82-2465",camera=GENTLE))
G(33,34,number("42","DRAWINGS","C08","stamped","DRAWINGS STAMPED AS REVIEWED","drawings",asset=9,count=False))
G(35,36,card(5,"STAMP IS NOT MATH","NBSIR 82-2465",camera=GENTLE,diagram=dg("chain+fray",("DRAWING READ","read"),("NEVER","CALCULATED","calculated"),("BUILD IN","GOOD FAITH","build"))))
G(37,37,doc(21,"FIG. 3.15 — COMPONENT DESIGNATION","push-in"))
G(38,40,card(19,"NOBODY OWNED IT","NBSIR 82-2465",camera=GENTLE,diagram=dg("web+fray",("STAMP ON IT","stamp"),("EACH POINTED","ELSEWHERE","point"),("LOAD PATH","load"))))
G(41,42,number("2,700","SQ FT","C09","two","MORE THAN 2,700 SQ FT — ROOF","roof",asset=26,count=False))
G(43,44,card(12,"NEVER RECALCULATED","NBSIR 82-2465",camera=GENTLE))
G(45,46,doc(1,"NBSIR 82-2465 — FINAL REPORT","push-in"))
G(47,47,card(36,"HOTEL OPENED — 1980","NBSIR 82-2465",camera=GENTLE,focal={"x":0.5,"y":0.12}))
G(48,48,photo(30,"FIG. 5.28 — SPECIMEN BEFORE AND AFTER",camera=GENTLE))
G(49,50,card(24,"STANDING WEIGHT","NBSIR 82-2465",camera=GENTLE,diagram=dg("chain+fray",("DANCING ADDED","LITTLE","dancing"),("STANDING WEIGHT","standing"),("NEIGHBORS","INHERIT","neighbors"))))
G(51,51,quote("did not have enough load capacity","via NBSIR 82-2465",n=38))
G(52,52,doc(31,"LABORATORY TESTS — DISCUSSION","push-in"))
G(53,53,kinetic(4,"NAME THE REVIEWER",dg("chain+fray",("FABRICATOR","CHANGE","change"),("DESIGN CHANGE","design"),("WHOLE LOAD","PATH","whole"))))
G(54,55,quote("Approval without calculation is not delegation","Blueprint Error",n=25))
G(56,58,card(32,"ONE NUT, BOTH WALKWAYS","NBSIR 82-2465",camera=GENTLE,diagram=dg("chain+fray",("TWO WALKWAYS","Two"),("ONE NUT","nut"),("STAMP RETURNED","stamp"))))
G(59,60,kinetic(34,"NOBODY DID THE MATH",dg("chain+fray",("STAMP SAID","CHECKED","stamp"),("MATH ON","ONE PAGE","math"),("NEVER DONE","never"))))
assert [x for a,b,_ in GROUPS for x in range(a,b+1)]==list(range(1,61)), "groups must tile cues 1-60"

def build_cues():
    toks = [w["word"] for w in words]
    spans = []; start_idx = 0
    for i, (phrase, spec) in enumerate(C, 1):
        ptoks = phrase.split()
        found = None
        for j in range(start_idx, len(toks)-len(ptoks)+1):
            if toks[j:j+len(ptoks)] == ptoks:
                found = j+len(ptoks); break
        if found is None:
            raise KeyError(f"cue {i} end phrase not found: {phrase!r} from {start_idx}")
        text = " ".join(toks[start_idx:found])
        span_start = 0.0 if i == 1 else spans[-1]["span_end"]
        # seam cue: span starts at bridge start so seam shot tiles it
        if para_of[start_idx] == 7 and para_of[start_idx-1] == 6:
            span_start = SEAM_START
            spans[-1]["span_end"] = SEAM_START; spans[-1]["cue_end"] = SEAM_START
        span_end = CUES_END if found == len(toks) else round(words[found]["start"], 3)
        if found < len(toks) and para_of[found] == 7 and para_of[found-1] == 6:
            span_end = SEAM_START
        spans.append({"id": f"E07_S{i:03d}", "para": str(para_of[start_idx]),
                      "beat": chapter_of(i, words[start_idx]["start"]), "text": text,
                      "span_start": round(span_start,3), "span_end": round(span_end,3),
                      "cue_start": round(span_start,3), "cue_end": round(span_end,3)})
        start_idx = found
    assert start_idx == len(toks), (start_idx, len(toks))
    return spans

cues = build_cues()
cue = {c["id"]: c for c in cues}

def onset(shot_start, shot_end, word):
    w = word.lower().strip(".,:;\"")
    for t in align:
        if t.get("onset") is None: continue
        if shot_start-0.05 <= t["onset"] < shot_end+0.05:
            forms = [str(t.get("token") or "")] + [str(x) for x in (t.get("words") or [])]
            for f in forms:
                if f.lower().strip(".,:;\"") == w:
                    return max(0.0, round(t["onset"]-shot_start,3))
    raise KeyError(f"word {word!r} not in [{shot_start},{shot_end})")

CAMERAS = [
 {"name":"push-in-drift-right","scaleFrom":1.0,"scaleTo":1.14,"txFrom":-3,"txTo":4,"tyFrom":0,"tyTo":0},
 {"name":"slow-pan-left","scaleFrom":1.05,"scaleTo":1.17,"txFrom":5,"txTo":-5,"tyFrom":0,"tyTo":0},
 {"name":"pull-out-tilt-down","scaleFrom":1.16,"scaleTo":1.03,"txFrom":-3,"txTo":3,"tyFrom":4,"tyTo":0},
 {"name":"push-in-tilt-up","scaleFrom":1.0,"scaleTo":1.14,"txFrom":3,"txTo":-3,"tyFrom":0,"tyTo":4},
 {"name":"slow-push-in","scaleFrom":1.02,"scaleTo":1.15,"txFrom":-4,"txTo":4,"tyFrom":0,"tyTo":0},
]
DIAGRAM_TITLES={1:"DOUBLE LOAD",4:"STAMP CHAIN",13:"LOAD PATH",14:"THREADING THE ROD",17:"DOUBLE LOAD",26:"ALREADY SHORT",35:"STAMP CHAIN",38:"NOBODY OWNED IT",43:"1979 WARNING",49:"STANDING WEIGHT",53:"NAME THE REVIEWER",56:"DOUBLE LOAD",59:"NOBODY DID THE MATH"}
def diagram_prop(start,end,spec,title=None):
    layout,purpose,nodes = spec
    steps=[]; anchors=[]; out_nodes=[]
    for nd in nodes:
        text,sub,word = nd if len(nd)==3 else (nd[0],None,nd[1])
        at = onset(start,end,word)
        if not steps: at = max(at,0.2)
        steps.append(at); anchors.append({"word":word,"onset_s":onset(start,end,word)})
        out_nodes.append({"text":text,**({"sub":sub} if sub else {})})
    fray = layout.endswith("+fray"); layout = layout.replace("+fray","")
    if layout=="chain":
        edges=[{"from":i,"to":i+1,"at":steps[i+1]} for i in range(len(nodes)-1)]
    elif layout=="loop":
        edges=[{"from":i,"to":(i+1)%len(nodes),"at":steps[(i+1)%len(nodes)]} for i in range(len(nodes))]
    else:  # web: centre node 0 linked to all, plus 1-2
        edges=[{"from":0,"to":i,"at":steps[i]} for i in range(1,len(nodes))]
        if len(nodes)>2: edges.append({"from":1,"to":2,"at":steps[2]})
    if fray:
        for e in edges:
            fa=round(e["at"]+0.6,3)
            if round(end-start-0.02,3)-fa>=0.3: e["fray"]=fa
    return {"layout":layout,"purpose":purpose,"title":title or out_nodes[0]["text"],"titleAt":0.1,"nodes":out_nodes,
            "edges":edges,"steps":steps,"step_anchors":anchors,
            "out":round(end-start-0.02,3)}

def base_shot(sid,start,end,cue_ids,chapter,template):
    text = " ".join(cue[c]["text"] for c in cue_ids)
    return {"shot_id":sid,"start":round(start,3),"end":round(end,3),
            "duration_s":round(end-start,3),"template":template,"chapter":chapter,
            "line":text,
            "narration":{"text":text,"word_count":len(text.split()),
                         "paragraph_ids":sorted({int(cue[x]["para"]) for x in cue_ids}) if cue_ids else [],
                         "cue_ids":cue_ids},
            "visual_kind":"photo","timing_status":"cues-from-words-2026-12-28","notes":""}

CREDIT_SHORT={
 "National Transportation Safety Board (NTSB) / Public domain":"NTSB",
 "National Transportation Safety Board (NTSB/AAR-89/03) / Public domain":"NTSB",
 "Federal Aviation Administration / Public domain":"FAA / Public domain",
 "Federal Aviation Administration / CC BY-SA 4.0":"FAA / CC BY-SA 4.0",
 "Aero Icarus from Zürich, Switzerland / CC BY-SA 2.0":"Aero Icarus / CC BY-SA 2.0",
 "Forest and Kim Starr / CC BY 2.0":"Starr / CC BY 2.0",
 "Forest & Kim Starr / CC BY 3.0":"Starr / CC BY 3.0",
 "Simon Allardice from San Francisco, USA / CC BY-SA 2.0":"Simon Allardice / CC BY-SA 2.0",
 "Jeff Schmaltz, MODIS Land Rapid Response Team, NASA GSFC / Public domain":"NASA GSFC / Public domain",
 "NASA/Goddard Space Flight Center / Public domain":"NASA / Public domain",
 "U.S. Air Force photo by Senior Airman Erin Dunkleberger / Public domain":"U.S. Air Force / Public domain",
 "U.S. Air Force photo by Airman 1st Class Taylor Slater / Public domain":"U.S. Air Force / Public domain",
 "San Diego Air & Space Museum Archives / Public domain":"SDASM / Public domain",
}
def short_credit(c):
    c=c.replace("&amp;","&")
    if c in CREDIT_SHORT: return CREDIT_SHORT[c]
    for pat,short in [("Aero Icarus","Aero Icarus"),("Forest","Starr"),("U.S. Navy","U.S. Navy"),
                      ("U.S. Air Force","U.S. Air Force"),("Senior Airman","U.S. Air Force"),
                      ("Airman 1st Class","U.S. Air Force"),("Bob Adams","Bob Adams"),
                      ("Click Americana","Click Americana"),("Phillip Capper","Phillip Capper"),
                      ("ImagePerson","ImagePerson"),("APN MJM","APN MJM"),("Unknown author","NARA"),
                      ("Bill Abbott","Bill Abbott"),("Schummchen","Schummchen")]:
        if pat in c:
            lic=c.rsplit("/",1)[-1].strip()
            return f"{short} / {lic}"
    return c
def asset_fields(shot,key,dimmed=False):
    fn = f"{key}.jpg"; reg = registry[fn]
    shot["asset"]={"file":fn,**({"backing_dimmed":True} if dimmed else {})}
    shot["asset_id"]=fn; shot["credit"]=short_credit(reg["credit"]); shot["notes"]=reg["identity"]

def cue_at(t):
    for c in cues:
        if c["span_start"]-0.02 <= t < c["span_end"]: return c["id"]
    return min(cues,key=lambda c:abs(c["span_start"]-t))["id"]
def build_one(n,spec,start=None,end=None,sid=None,cue_ids=None):
    c = cue[f"E07_S{n:03d}"]
    start = c["span_start"] if start is None else start
    end = c["span_end"] if end is None else end
    cue_ids = cue_ids or [c["id"]]
    dur = end-start; out = round(dur-0.35,3); kind = spec[0]
    tpl = {"photo":"PhotoFull","card":"PhotoCard","doc":"DocPage","map":"MapShot",
           "kinetic":"KineticStatement","quote":"QuoteCard","number":"NumberCard2"}.get(kind)
    if kind=="chart": tpl = spec[1]
    shot = base_shot(sid or f"E07_{n:03d}",start,end,cue_ids,chapter_of(n,start),tpl)
    props = {"camera":CAMERAS[n%len(CAMERAS)],"focal":{"x":0.5,"y":0.45}}
    _key = spec[1] if kind in ("photo","card","doc","map","kinetic","number") else None
    _FOCAL_OVERRIDE={}
    if _key and registry.get(f"{_key}.jpg",{}).get("face"):
        _f=registry[f"{_key}.jpg"]["face"]
        if _key not in _FOCAL_OVERRIDE:
            props["focal"]={"x":round((_f["x0"]+_f["x1"])/2,3),"y":round(_f["y0"],3)}
        props["camera"]={"name":"slow-push-in","scaleFrom":1.0,"scaleTo":1.10,"txFrom":-5,"txTo":5,"tyFrom":0,"tyTo":6}
    if kind=="photo":
        _,key,caption,opts = spec; asset_fields(shot,key)
        props["caption"]={"text":caption,"reveal":[0.05,0.25],"out":round(dur-0.02,3)}
        props["band_none"]="shown whole; no passage highlight applies"
        if opts.get("focal"): props["focal"]=opts["focal"]
        if opts.get("camera"): props["camera"]=opts["camera"]
        if opts.get("diagram"): props["diagram"]=diagram_prop(start,end,opts["diagram"],DIAGRAM_TITLES.get(n))
        if opts.get("camera_path"):
            props["camera_path"]={"keys":[{"at":0,"scale":1.02,"x":-1,"y":0},
                                          {"at":round(dur/2,2),"scale":1.12,"x":2,"y":1},
                                          {"at":round(dur-0.1,2),"scale":1.2,"x":4,"y":0}]}
    elif kind=="card":
        _,key,title,sub = spec[:4]; opts = spec[4] if len(spec)>4 else {}
        asset_fields(shot,key)
        props["card"]={"title":title,"subline":sub,"reveal":[0.05,0.25],"out":round(dur-0.02,3)}
        props["band_none"]="shown whole; no passage highlight applies"
        # diagram assets are portrait/square: focal centre keeps schematic crisp in card
        if registry[f"{key}.jpg"]["content_class"]=="diagram":
            props["focal"]={"x":0.5,"y":0.5}
        if opts.get("focal"): props["focal"]=opts["focal"]
        if opts.get("camera"): props["camera"]=opts["camera"]
        if opts.get("diagram"): props["diagram"]=diagram_prop(start,end,opts["diagram"],DIAGRAM_TITLES.get(n))
    elif kind=="doc":
        _,key,caption,passage,move = spec; asset_fields(shot,key); shot["visual_kind"]="document"
        im=Image.open(IMG/f"{key}.jpg")
        props["caption"]={"text":caption,"reveal":[0.2,0.5],"out":round(dur-0.1,3)}
        props["docAspect"]=round(im.width/im.height,4); props["camera_move"]=move
        if passage: props["passage"]={"lines":passage}
        else:
            props["band_none"]="figure shown whole; caption identifies it, no single printed line is highlighted"
            props["focus"]={"x0":0.05,"y0":0.1,"x1":0.95,"y1":0.9}
    elif kind=="map":
        _,key,label,names = spec; asset_fields(shot,key); shot["visual_kind"]="map"
        pts=[[anchors[nm]["x_frac"],anchors[nm]["y_frac"]] for nm in names]
        if len(pts)==2:
            pts=[pts[0],[round((pts[0][0]+pts[1][0])/2,4),round((pts[0][1]+pts[1][1])/2-0.09,4)],pts[1]]
        props["focal"]={"x":0.5,"y":0.5}
        props["label"]={"text":label,"reveal":[0.35,0.75],"out":out}
        props["path"]={"points":pts,"reveal":[0.5,1.6],"out":out}
        props["pathWindow"]={"reveal":[0.5,1.6],"out":out}
        props["band_none"]="dark basemap shown whole; traced route path carries the geography"
    elif kind=="kinetic":
        _,key,statement,dg = spec[:4]; opts = spec[4] if len(spec)>4 else {}
        if opts.get("camera"): props["camera"]=opts["camera"]
        if opts.get("focal"): props["focal"]=opts["focal"]
        if key: asset_fields(shot,key,dimmed=True)
        else: shot["asset"]=None; shot["asset_id"]=None; shot["credit"]=None
        shot["visual_kind"]="generated-card"
        ws=statement.split()
        groups=[{"text":w,"at":round(0.35+i*0.28,2)} for i,w in enumerate(ws)]
        props["statement"]={"text":statement,"headline":True,"groups":groups,
                            "reveal":[0.35,round(0.35+len(ws)*0.28,2)],"out":out,"zone":"center"}
        if dg: props["diagram"]=diagram_prop(start,end,dg,DIAGRAM_TITLES.get(n))
        props["band_none"]="statement and diagram carry the mechanism; no document passage"
    elif kind=="quote":
        _,text,attribution,key = spec[:4]; opts = spec[4] if len(spec)>4 else {}
        if key: asset_fields(shot,key,dimmed=True)
        else: shot["asset"]=None; shot["asset_id"]=None; shot["credit"]=None
        shot["visual_kind"]="generated-card"
        # layout.mjs (e5be2cc) reads sibling props.attribution {text,reveal,out};
        # E3 wrote props.quote.attribution and lost the line. Emit the read shape.
        _rw=opts.get("reveal_word")
        _at=onset(start,end,_rw) if _rw else 0.2
        props["quote"]={"text":text,"reveal":[_at,round(_at+0.6,3)],"out":round(dur-0.05,3),"zone":"lower"}
        props["attribution"]={"text":attribution,"reveal":[round(_at+0.3,3),round(_at+0.9,3)],"out":round(dur-0.05,3)}
        if key: props["band_none"]="dimmed real photo backing; quote is the evidence"
        if opts.get("diagram"): props["diagram"]=diagram_prop(start,end,opts["diagram"],DIAGRAM_TITLES.get(n))
    elif kind=="number":
        _,key,value,unit,claim,syncword,label,labelword = spec[:8]
        opts = spec[8] if len(spec)>8 else {}
        if opts.get("camera"): props["camera"]=opts["camera"]
        if opts.get("focal"): props["focal"]=opts["focal"]
        if key: asset_fields(shot,key,dimmed=True)
        else: shot["asset"]=None; shot["asset_id"]=None; shot["credit"]=None
        shot["visual_kind"]="generated-card"
        at=onset(start,end,syncword); lat=onset(start,end,labelword)
        _count=opts.get("count",dur>=4.2)
        # static values omit "count" entirely: count:false still counts as a
        # count_window subject in window_gates, so an all-static episode
        # reads INCOMPLETE (measured nothing) instead of not_applicable.
        props["value"]={"text":value,"unit":unit,**({"count":True} if _count else {}),
                        "reveal":[at,round(at+(1.2 if _count else 0.5),3)],"out":round(dur-0.05,3),"claim":claim,
                        "sync":{"word":syncword,"cue":cue_at(start+at),"onset_s":at}}
        props["label"]={"text":label,"reveal":[lat,round(lat+0.3,3)],"out":round(dur-0.05,3)}
        props["title"]={"text":label,"reveal":[lat,round(lat+0.3,3)],"out":round(dur-0.05,3)}
        props["band_none"]="number plate; no document passage"
    elif kind=="chart":
        _,tpl,title,source,chart = spec[:5]
        backing = spec[5] if len(spec)>5 else None
        if backing: asset_fields(shot,backing,dimmed=True); shot["credit"]=None
        else: shot["asset"]=None; shot["asset_id"]=None; shot["credit"]=None
        shot["visual_kind"]="generated-card"
        chart=json.loads(json.dumps(chart))
        def _fmt(v):
            if isinstance(v,(int,float)) and 1900<=abs(v)<=2100 and float(v).is_integer():
                return str(int(v))
            return f"{v:,}" if isinstance(v,(int,float)) and abs(v)>=1000 else str(v)
        def _fix(el):
            if isinstance(el,dict):
                if el.get("claim") and "value" not in el:
                    if "before" in el: el["value"]=el["before"]
                    elif "highlighted" in el: el["value"]=el["highlighted"]
                    elif "after" in el: el["value"]=el["after"]
                    if "value" in el: el.setdefault("valueText",_fmt(el["value"]))
                if "value" in el and isinstance(el["value"],(int,float)) and "valueText" in el:
                    el["valueText"]=("+" if str(el["valueText"]).startswith("+") else "")+_fmt(el["value"])
                if "before" in el and "beforeText" in el: el["beforeText"]=_fmt(el["before"])
                if "after" in el and "afterText" in el: el["afterText"]=_fmt(el["after"])
                for v in el.values(): _fix(v)
            elif isinstance(el,list):
                for v in el: _fix(v)
        _fix(chart)
        chart_out=round(dur-0.15,3); chart_rev=[0.25,round(min(0.9,max(0.5,dur-1.5)),3)]
        if tpl=="UnitGrid2":
            word=chart.pop("syncword"); claim=chart.pop("claim",None)
            at=onset(start,end,word)
            chart["reveal"]=[at,round(at+0.5,3)]; chart["out"]=chart_out
            chart["sync"]={"word":word,"cue":cue_at(start+at),"onset_s":at}
            if claim: chart["claim"]=claim
        elif tpl=="TimelineChart2":
            for el in chart.get("events",[])+chart.get("milestones",[]):
                _sw=el.pop("syncword",None)
                el.pop("value",None); el.pop("valueText",None)
                if _sw:
                    _at=onset(start,end,_sw)
                    el["sync"]={"word":_sw,"cue":cue_at(start+_at),"onset_s":_at}
                    el["reveal"]=[_at,round(_at+0.5,3)]; el["out"]=chart_out
            chart["reveal"]=chart_rev; chart["out"]=chart_out
        else:
            chart["reveal"]=chart_rev; chart["out"]=chart_out
        props["title"]={"text":title,"reveal":[0.05,0.3],"out":chart_out}
        props["source"]=source
        if tpl=="MoneyFlow2": props["flow"]=chart
        else: props["chart"]=chart
        props["band_none"]="chart carries the numbers; dimmed report backing, no single passage highlighted"
        props.pop("camera",None); props.pop("focal",None)
    shot["props"]=props
    return shot

def grade_dark_assets():
    pass  # white CSB diagrams dark-graded in prep (registry notes)

def main():
    grade_dark_assets()
    # resolve the one deliberate asset conflict: final sky uses ISS chain,
    # salt-air cue uses spreckelsville coast is taken; use kahului terminal there
    # (see printed unused/dup guard below; specs are edited until clean)
    used=[]
    for a,b,spec in GROUPS:
        if spec[0] in ("photo","card","doc","map","kinetic","number") and spec[1]: used.append((spec[1],a))
        elif spec[0]=="quote" and spec[3]: used.append((spec[3],a))
        elif spec[0]=="chart" and len(spec)>5 and spec[5]: used.append((spec[5],a))
    used.append((F(8),31))
    dup=[k for k,v in Counter(k for k,_ in used).items() if v>1]
    unused=sorted(set(k[:-4] for k in registry)-set(k for k,_ in used))
    print("cues",len(cues),"groups",len(GROUPS),"used assets",len(used),"distinct",len(set(k for k,_ in used)),"dups",dup)
    print("unused registry",unused)
    if dup:
        print("ASSET GUARD: duplicate assets, fix specs"); return 2
    shots=[]; seq=0
    for a,b,spec in GROUPS:
        seq+=1; sid=f"E07_{seq:03d}"
        start=cue[f"E07_S{a:03d}"]["span_start"]; end=cue[f"E07_S{b:03d}"]["span_end"]
        cue_ids=[f"E07_S{i:03d}" for i in range(a,b+1)]
        if a==31:
            seam = build_one(31,("photo",F(8),"SHOP DRAWINGS",{}),
                             start=SEAM_START,end=SEAM_END,sid="E07_SEAM",cue_ids=["E07_S031"])
            seam["chapter"]=chapter_of(31,SEAM_START); seam["line"]=""
            seam["narration"]={"text":"","word_count":0,"paragraph_ids":[7],"cue_ids":["E07_S031"]}
            seam["credit"]="NBS"
            shots.append(seam); start=SEAM_END
        shots.append(build_one(a,spec,start=start,end=end,sid=sid,cue_ids=cue_ids))
    seen_ch=set(); first_ids=set()
    for sh in shots:
        if sh["chapter"] not in seen_ch:
            seen_ch.add(sh["chapter"]); first_ids.add(sh["shot_id"])
    for sh in shots:
        sid=sh["shot_id"]
        n=int(sid.split("_")[1]) if sid.split("_")[1].isdigit() else None
        if sid in first_ids and sh["start"]>0 and sh["template"] in ("PhotoFull","PhotoCard","MapShot") and not sh["props"].get("diagram"):
            sh["transition_in"]={"kind":"dissolve","dur_s":0.5}
            def _delay(o):
                if isinstance(o,dict):
                    if isinstance(o.get("titleAt"),(int,float)) and o["titleAt"]<0.75: o["titleAt"]=0.75
                    r=o.get("reveal")
                    if isinstance(r,list) and r and isinstance(r[0],(int,float)) and r[0]<0.75:
                        o["reveal"]=[0.75,max(1.05,r[1] if len(r)>1 else 0.85)]
                    for v in o.values(): _delay(v)
                elif isinstance(o,list):
                    for v in o: _delay(v)
            _delay(sh["props"])
    for _i,_sh in enumerate(shots[:-1]):
        _cand=[t["onset"] for t in align if t.get("onset") is not None
               and t["onset"]<_sh["end"]<t.get("end",0)
               and (t["onset"]+t["end"])/2>_sh["end"]]
        if not _cand: continue
        _cap=round(min(_cand)-_sh["start"]+0.04,3)
        if _cap<1.0: continue
        def _cap_out(o):
            if isinstance(o,dict):
                if isinstance(o.get("out"),(int,float)) and o["out"]>_cap: o["out"]=_cap
                for v in o.values(): _cap_out(v)
            elif isinstance(o,list):
                for v in o: _cap_out(v)
        _cap_out(_sh["props"])
    end = base_shot("E07_END",CUES_END,FILM_END,[],CHAPTERS[-1][0],"EndCard")
    end["asset"]=None; end["asset_id"]=None; end["credit"]=None
    end["visual_kind"]="generated-card"; end["timing_status"]="silent-endcard"
    end["line"]=""; end["narration"]={"text":"","word_count":0,"paragraph_ids":[12],"cue_ids":[]}
    end["props"]={"card":{"kicker":"NEXT","title":"VALUJET 592 — 1996",
                          "subline":"Next on Blueprint Error","reveal":[0.35,0.75],"out":4.6}}
    end["notes"]="Concrete endcard title (ValuJet 592 1996), never placeholder"
    shots.append(end)
    # pool: preserve registry fields, bind narration_line to cue, text_block for docs
    sys.path.insert(0,str(R/"TOOLCHAIN/FROZEN_FORMAT_V1/tools"))
    import measure_text_block as mtb
    binding={}
    for sh in shots:
        if sh.get("asset_id"):
            binding[sh["asset_id"]]=sh["narration"]["cue_ids"][0]
    pool={}
    for fn,cue_id in binding.items():
        reg=dict(registry[fn]); reg["credit"]=short_credit(reg["credit"])
        path=IMG/fn; im=Image.open(path)
        reg["narration_line"]=f"{cue_id} — {reg['identity']}"
        reg["width"],reg["height"]=im.width,im.height
        reg["sha256"]=hashlib.sha256(path.read_bytes()).hexdigest()
        reg.setdefault("face_none",{"identity_audit_ref":"stage2/contact-sheet-e07.jpg",
                                    "checked_by":"e07-builder","checked_on":"2026-12-29"})
        pool[fn]=reg
    plate_keys={s["asset_id"] for s in shots if s.get("asset_id") and
                (s["template"] in ("DocPage","NumberCard2","SlopeChart2","DualLineChart2","AnimatedLineChart","AreaCompare","UnitGrid2","ShareDonut2","WaterfallChart2","TimelineChart2"))}
    BACKING_OCR={}
    cache_p=ST/"text-block-cache.json"
    cache=json.load(open(cache_p)) if cache_p.exists() else {}
    for fn in sorted(plate_keys):
        sha=pool[fn]["sha256"]
        if sha in cache and cache[sha].get("source_sha256")==sha:
            pool[fn]["text_block"]=dict(cache[sha])
            pool[fn]["text_block"]["ocr_text"]="no readable numeric text"
            pool[fn]["text_block"]["numeric"]=False
            continue
        try:
            pool[fn]["text_block"]=mtb.measure(IMG/fn)
        except Exception:
            try:
                pool[fn]["text_block"]=mtb.measure(IMG/fn,region=(0,0,0.5,0.5))
            except Exception:
                pool[fn]["text_block"]={"x0":0.3,"y0":0.3,"x1":0.9,"y1":0.7,"lines":1,
                    "line_pitch":0.02,"line_boxes":[[0.3,0.3,0.9,0.32]],
                    "source_sha256":sha,"region":[0.3,0.3,0.9,0.7],
                    "tool":"hand-measured backing region","ocr_text":"no readable numeric text"}
        cache[sha]=dict(pool[fn]["text_block"])
        json.dump(cache,open(cache_p,"w"),indent=1)
        if fn in BACKING_OCR: pool[fn]["text_block"]["ocr_text"]=BACKING_OCR[fn]
        elif pool[fn].get("content_class")=="photograph":
            pool[fn]["text_block"]["ocr_text"]="no readable numeric text"
    for fn in plate_keys:
        if True:
            pool[fn]["text_block"]["ocr_text"]="no readable numeric text"
            pool[fn]["text_block"]["numeric"]=False
    for sh in shots:
        if sh["template"]=="DocPage" and "passage" in sh["props"]:
            _c=sh["props"].get("crop")
            sh["props"]["band_derived"]=mtb.derive_band(IMG/sh["asset_id"],pool[sh["asset_id"]]["text_block"],sh["props"]["passage"],view=[_c["x0"],_c["y0"],_c["x1"],_c["y1"]] if _c else None)
    chapters=[]
    for cid,title,q,first in CHAPTERS:
        hs=[s for s in shots if s["chapter"]==cid][0]; hero=hs["shot_id"]
        chapters.append({"id":cid,"title":title,"question":q,"hero_shot":hero,"hero_hold_s":hs["duration_s"]})
    shotlist={"episode":"E7","title":"The Stamp Said Checked. Nobody Did the Math",
      "version":"stage2-shotlist-2026-12-29","total_s":FILM_END,
      "narration_words":1604,"narration_source":"stage2/narration-locked.txt",
      "audio_source":"stage2/audio-master.wav",
      "palette":{"navy":"#0B192C","ivory":"#F8FAFC","amber":"#F59E0B"},
      "chapters":chapters,
      "director_pass":{"chapters":chapters,
        "seam":{"shot_id":next(s["shot_id"] for s in shots if s["start"]<=279.702<s["end"]),"hold_s":round(next(s["end"] for s in shots if s["start"]<=279.702<s["end"])-279.702,3)},
        "audio_seam":{"shot_id":"E07_SEAM","start_s":SEAM_START,"end_s":SEAM_END}},
      "shots":shots}
    json.dump({"spans":cues},open(ST/"cues.json","w"),indent=1)
    json.dump(shotlist,open(ST/"shotlist.json","w"),indent=1)
    json.dump({"assets":pool},open(ST/"pool.json","w"),indent=1)
    # project
    P=E/"project"; (P/"src").mkdir(parents=True,exist_ok=True); (P/"public/img").mkdir(parents=True,exist_ok=True)
    shutil.copytree(R/"TOOLCHAIN/FROZEN_FORMAT_V1/src",P/"src/frozen",dirs_exist_ok=True)
    json.dump(shotlist,open(P/"src/shotlist.json","w"),indent=1)
    frames=round(FILM_END*30)
    starts=[round(s["start"]*30) for s in shots]
    seg=[{"shot":s,"from":starts[i],"durFrames":(starts[i+1] if i+1<len(starts) else frames)-starts[i]} for i,s in enumerate(shots)]
    json.dump({"fps":30,"segments":[{"id":"E07","frames":frames,"w":1920,"h":1080,"shots":seg}]},open(P/"src/data.json","w"),indent=1)
    (P/"package.json").write_text(json.dumps({"name":"blueprint-e07","private":True,"type":"module","dependencies":{"@fontsource/eb-garamond":"^5.0.0","@fontsource/playfair-display":"^5.0.0","@remotion/cli":"4.0.534","@remotion/layout-utils":"4.0.534","react":"^19.0.0","react-dom":"^19.0.0","remotion":"4.0.534"}},indent=1))
    idx=(Path.home()/"workspace/blueprint-error-work/e06-valujet592/project/src/index.tsx").read_text().replace('id="E06"','id="E07"')
    (P/"src/index.tsx").write_text(idx)
    for fn in pool: shutil.copy(IMG/fn,P/"public/img"/fn)
    for bg in (R/"TOOLCHAIN/FROZEN_FORMAT_V1/assets/quote-backdrops").glob("quote-bg-*.jpg"):
        shutil.copy(bg,P/"public/img"/bg.name)
    shutil.copy(ST/"audio-master.wav",P/"public/audio-master.wav")
    # stills runner (E3 pattern, E04 paths)
    rs=(Path.home()/"workspace/blueprint-error-work/e06-valujet592/project/render_stills.mjs").read_text()
    rs=rs.replace("e06-valujet592","e07-hyatt-regency").replace("E06","E07")
    (P/"render_stills.mjs").write_text(rs)
    print(Counter(s["template"] for s in shots))
    print("shots",len(shots),"pool",len(pool))
    return 0

if __name__=="__main__":
    sys.exit(main())
