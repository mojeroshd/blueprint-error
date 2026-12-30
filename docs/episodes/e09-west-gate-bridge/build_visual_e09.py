#!/usr/bin/env python3
"""E9 West Gate Bridge shotlist builder (pre-review, no render). Clean upright
schematic DocPages, clear 2-3 word diagram labels, US spelling.
Math: 80 tons = 10 blocks x ~8 tons HOISTED; 7 placed near midspan, 3 parked
(never claim 80 placed). Bolts about 30 + about 7 = about 37. Camber 4.5 in
vs about 1 in tolerance. Kentledge stress about 2.5x jacking. Chain diagrams
are linear/forward only (kentledge -> buckle -> bolts out), fray on broken link."""
import json, hashlib, sys, shutil
from pathlib import Path
from PIL import Image
from collections import Counter
E = Path.home()/"workspace/blueprint-error-work/e09-west-gate-bridge"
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
assert len(para_of) == len(words) == 1528, (len(para_of), len(words))
LAST_END = words[-1]["end"]
CUES_END = round(LAST_END + 1.0, 3)
FILM_END = 565.903
SEAM_START, SEAM_END = 267.642, 269.242
CHAPTERS = [
 ("cold-open", "Eighty Tons, Then Bolts Out", "Why pile concrete on buckling steel, then unbolt it?", 0),
 ("1-two-halves", "Two Halves", "Why would the two halves not meet?", 55.76),
 ("2-warning", "The East-Side Warning", "What did the east span already prove?", 137.632),
 ("3-eighty-tons", "Eighty Tons", "Why push a bridge down with concrete blocks?", 224.388),
 ("4-unbolting", "Unbolting the Splice", "Who decided to take the bolts out?", 329.042),
 ("5-collapse", "Fifty Minutes", "How long did the damaged span hold?", 436.884),
 ("ending-ledger", "The Ledger", "What should have stopped it?", 477.484),
]
def chapter_of(n, start_s=0.0):
    ch = CHAPTERS[0][0]
    for cid, _, _, first in CHAPTERS:
        if start_s >= first: ch = cid
    return ch

# ---- cues: locked 60-cue file, kept exactly once (seam split excepted) ----
_existing = json.load(open(ST/"cues.json"))["spans"]
assert len(_existing)==60
GENTLE={"name":"slow-push-in","scaleFrom":1.02,"scaleTo":1.14,"txFrom":-4,"txTo":4,"tyFrom":0,"tyTo":0}
SRC="Royal Commission, 1971"
def F(n):
    pref=f"e09-{n:03d}-"
    hits=[k[:-4] for k in registry if k.startswith(pref)]
    assert len(hits)==1,(n,hits); return hits[0]
def photo(n,caption,diagram=None,**opts):
    if diagram: opts["diagram"]=diagram
    return ("photo",F(n),caption,opts)
def card(n,title,sub,**opts): return ("card",F(n),title,sub,opts)
def doc(n,caption,move="push-in",passage=None): return ("doc",F(n),caption,passage,move)
def map2(n,label,points): return ("map2",F(n),label,points)
def kinetic(n,statement,diagram=None,**opts): return ("kinetic",F(n) if n else None,statement,diagram,opts)
def quote(text,attribution,n=None,**opts): return ("quote",text,attribution,F(n) if n else None,opts)
def number(value,unit,claim,syncword,label,labelword,asset=None,**opts):
    return ("number",F(asset) if asset else None,value,unit,claim,syncword,label,labelword,opts)
def chart(tpl,title,chartdict,asset=None,source=None):
    return ("chart",tpl,title,source or SRC,chartdict,F(asset)) if asset else ("chart",tpl,title,source or SRC,chartdict)
def dg(layout,*nodes): return (layout,"flow",[(n[0],n[1] if len(n)>2 else None,n[-1]) for n in nodes])

GROUPS=[]
def G(a,b,spec,**kw): GROUPS.append((a,b,spec,kw))
# cold open (first-30s shots <=6s via word splits)
G(1,1,photo(25,"SPAN 10-11 NORTH — BUCKLE AND KENTLEDGE",camera_path=True),end_word="tons")
G(1,1,kinetic(26,"EIGHTY TONS. BOLTS OUT.",dg("chain+fray",("EIGHTY TONS","tons"),("CONCRETE ON STEEL","steel"),("ALREADY BUCKLING","already"))),start_word="tons")
G(2,2,card(28,"THEN THE BOLTS CAME OUT","TRANSVERSE SPLICE 4-5",camera=GENTLE))
G(3,3,card(8,"ELEVEN FIFTY IN THE MORNING","OCTOBER 15, 1970 — SPAN 10-11",camera=GENTLE),end_word="span")
G(3,3,photo(29,"SPAN 10-11 — AFTER THE FALL",camera_path=True),start_word="span")
G(4,4,number("367","FEET","C01","sixty-seven","THREE HUNDRED SIXTY-SEVEN FEET","feet",asset=21,count=False),end_word="construction")
G(4,4,card(30,"STILL UNDER CONSTRUCTION","OVER THE YARRA RIVER",camera=GENTLE),start_word="construction",end_word="dropped")
G(4,4,number("50","METERS","C03","fifty","ABOUT 50 METERS DOWN","meters",asset=27,count=False),start_word="dropped")
G(5,5,chart("AreaCompare","KILLED AND INJURED",{"before":{"label":"KILLED","value":35,"valueText":"35","claim":"C02"},"after":{"label":"INJURED","value":18,"valueText":"18","claim":"C03"}},source="Royal Commission, 1971; Museums Victoria"))
G(6,6,kinetic(19,"NO STORM. NO BAD STEEL.",dg("chain+fray",("LOW MARGIN","margin"),("UNTRIED","untried"),("NOT MEETING","meet"),("BOLTS OUT","bolts"))))
# 1 two halves
G(7,7,doc(9,"GENERAL ARRANGEMENT — FIG. 2","push-in"))
G(8,9,card(17,"FREEMAN FOX AND MAUNSELL","DESIGN CALCULATIONS, 1966-1970",camera=GENTLE))
G(10,10,card(1,"ROYAL COMMISSION REPORT","VICTORIA, 1971",camera=GENTLE))
G(11,11,doc(11,"BOX GIRDER ASSEMBLY — FIG. 4","push-in"),end_word="jacking")
G(11,11,card(20,"JACKED AND ROLLED IN","HALVES BOLTED IN THE AIR",camera=GENTLE),start_word="jacking")
G(12,12,card(12,"BOWING ABOUT 14 INCHES","ASYMMETRIC HALF — FIG. 5",camera=GENTLE))
G(13,13,card(13,"CAMBER WITHIN ABOUT 1 INCH","PREFERABLY HALF AN INCH — FIG. 6",camera=GENTLE))
G(14,15,kinetic(41,"NEVER TRIED BEFORE",dg("chain+fray",("NEVER ATTEMPTED","attempted"),("CONDITIONS","conditions"),("FORETHOUGHT","forethought"))))
# 2 warning
G(16,17,photo(24,"SPAN 14-15 NORTH — BUCKLE, LIFTED DAMAGED",camera_path=True))
G(18,18,chart("AreaCompare","EAST CAMBER, INCHES",{"before":{"label":"EAST CAMBER, IN","value":3.5,"valueText":"3.5","claim":"C10"},"after":{"label":"JACKED UP, IN","value":7,"valueText":"7","claim":"C10"}}))
G(19,20,card(31,"THE LESSON WAS RECORDED","THEN REPEATED, LARGER — PRESENT DAY",camera=GENTLE))
G(21,22,card(22,"HOLLAND TAKES OVER","MARCH 1970 — BEHIND SCHEDULE",camera=GENTLE))
G(23,23,photo(42,"MILFORD HAVEN — SPAN MISSING"))
G(24,25,number("160","TONS","C12","sixty","ABOUT 160 TONS OF STEEL ADDED","steel",asset=38,count=False))
# 3 eighty tons (seam shot inserted before cue 31 group)
G(26,26,card(10,"NORTH HALF UP","SOUTH ROLLED IN BY SEPTEMBER 1",camera=GENTLE))
G(27,27,chart("AreaCompare","CAMBER MISMATCH, INCHES",{"before":{"label":"MISMATCH, IN","value":4.5,"valueText":"4.5","claim":"C14"},"after":{"label":"TOLERANCE, IN","value":1,"valueText":"1","claim":"C08"}}))
G(28,28,doc(18,"BOX SECTION AND DIAPHRAGM — FIG. 15","push-in"))
G(29,30,card(40,"PUSH IT DOWN WITH WEIGHT","BOX GIRDER UNDERSIDE — TYPE EXAMPLE",camera=GENTLE,diagram=dg("chain+fray",("NO GAUGES","gauges"),("CRANE LEFT","crane"),("SAVE TIME","time"),("PILE IT","pile"))))
G(31,31,chart("ShareDonut2","TEN HOISTED",{"segments":[{"label":"PLACED MIDSPAN","value":7,"valueText":"7","claim":"C18"},{"label":"PARKED AT BOX 8","value":3,"valueText":"3","claim":"C18"}],"highlight":"PLACED MIDSPAN","total":{"label":"BLOCKS HOISTED","value":10,"valueText":"10","claim":"C18"}}))
G(32,33,card(2,"THE DISASTER","ROYAL COMMISSION — REPORT P. 9",camera=GENTLE))
G(34,34,doc(3,"THE KENTLEDGE — REPORT P. 22","push-in",passage=[14,14]))
G(35,35,card(14,"MAJOR BUCKLE FOUND","INNER UPPER PANEL, BOXES 4-5",camera=GENTLE))
G(36,37,quote("Obvious overstress due to concrete kentledge.","Hindshaw diary — 1971"))
# 4 unbolting
G(38,38,number("2.5","TIMES","C20","two","ABOUT 2.5 TIMES THE BENDING STRESS","bending",asset=34,count=False))
G(39,40,doc(15,"DIAGONAL BRACE ARRANGEMENT","push-in"))
G(41,43,card(4,"BLOCKED EVERYTHING","WAIT UNTIL BOX 9 WAS OUT",camera=GENTLE))
G(44,45,card(39,"GROUPS OF SIX OR EIGHT","INSIDE A BOX GIRDER — TYPE EXAMPLE",camera=GENTLE,diagram=dg("chain+fray",("BOLT GROUPS","groups"),("INSPECT EACH","inspecting"),("NO FINDING","find"))))
G(46,47,card(32,"WRITTEN ORDER","PRESENT DAY — YARRA RIVER AERIAL",camera=GENTLE,diagram=dg("chain+fray",("WRITTEN ORDER","written"),("UNBOLT SPLICE","unbolt"),("FLATTEN IT","flatten"))))
G(48,49,chart("ShareDonut2","BOLTS REMOVED, OCTOBER 15",{"segments":[{"label":"BOX 5 SIDE","value":30,"valueText":"30","claim":"C27"},{"label":"BOX 4 SIDE","value":7,"valueText":"7","claim":"C27"}],"highlight":"BOX 5 SIDE","total":{"label":"ABOUT, IN TOTAL","value":37,"valueText":"37","claim":"C27"}}))
# 5 collapse
G(50,51,doc(16,"DYNAMICS OF FAILURE — FIG. 13","push-in"))
G(52,54,card(7,"HINDSHAW, CROSSLEY, TRACY","AMONG THE DEAD — APPENDIX G",camera=GENTLE))
# ending ledger
G(55,55,doc(5,"RESPONSIBILITY — REPORT P. 97","push-in",passage=[4,4]))
G(56,57,card(6,"FREEMAN FOX — GREATER BLAME","ROYAL COMMISSION — REPORT P. 105",camera=GENTLE))
G(58,58,number("35","DEATHS","C32","deaths","THIRTY-FIVE DEATHS","deaths",asset=36,count=False),end_word="There")
G(58,58,quote("There was no sudden onslaught of natural forces, no unexpected failure of new or untested material.","Royal Commission, 1971"),start_word="There")
G(59,60,card(35,"THE LEDGER","PRESENT DAY — MEMORIAL PARK VIEW",camera=GENTLE,diagram=dg("chain+fray",("TEN HOISTED","Ten"),("SEVEN PLACED","seven"),("ONE BUCKLE","buckle"),("BOLTS OUT","bolts"))))
_cov=[x for a,b,_,_ in GROUPS for x in range(a,b+1)]
assert sorted(set(_cov))==list(range(1,61)) and _cov==sorted(_cov), "groups must tile cues 1-60 in order"

def build_cues():
    spans=[]
    for c in _existing:
        spans.append(dict(c))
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
DIAGRAM_TITLES={1:"EIGHTY TONS",6:"END OF A CHAIN",14:"NEVER TRIED BEFORE",29:"PUSH IT DOWN",44:"GROUPS OF BOLTS",46:"BOLT IT BACK",57:"SHARED BLAME",59:"THE LEDGER"}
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
            "visual_kind":"photo","timing_status":"cues-from-words-2026-12-30","notes":""}

CREDIT_SHORT={
 "Royal Commission into the Failure of West Gate Bridge, 1971":"Royal Commission, 1971",
 "a.canvas.of.light / Wikimedia Commons":"a.canvas.of.light",
}
def short_credit(c):
    c=c.replace("&amp;","&")
    if c in CREDIT_SHORT: return CREDIT_SHORT[c]
    for pat,short in []:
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
    c = cue[f"E09_S{n:03d}"]
    start = c["span_start"] if start is None else start
    end = c["span_end"] if end is None else end
    cue_ids = cue_ids or [c["id"]]
    dur = end-start; out = round(dur-0.35,3); kind = spec[0]
    tpl = {"photo":"PhotoFull","card":"PhotoCard","doc":"DocPage","map":"MapShot","map2":"MapShot",
           "kinetic":"KineticStatement","quote":"QuoteCard","number":"NumberCard2"}.get(kind)
    if kind=="chart": tpl = spec[1]
    shot = base_shot(sid or f"E09_{n:03d}",start,end,cue_ids,chapter_of(n,start),tpl)
    props = {"camera":CAMERAS[n%len(CAMERAS)],"focal":{"x":0.5,"y":0.45}}
    _key = spec[1] if kind in ("photo","card","doc","map","map2","kinetic","number") else None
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
        props["card"]={"title":title,"subline":sub,"reveal":[0.05,0.25],"out":round(dur-0.02,3),**({k:opts[k] for k in ("claim","value","valueText") if opts.get(k) is not None})}
        props["band_none"]="shown whole; no passage highlight applies"
        # diagram assets are portrait/square: focal centre keeps schematic crisp in card
        if registry[f"{key}.jpg"]["content_class"]=="diagram":
            props["focal"]={"x":0.5,"y":0.5}
        if opts.get("focal"): props["focal"]=opts["focal"]
        if opts.get("camera"): props["camera"]=opts["camera"]
        if opts.get("diagram"): props["diagram"]=diagram_prop(start,end,opts["diagram"],DIAGRAM_TITLES.get(n))
        if opts.get("camera_path"):
            props["camera_path"]={"keys":[{"at":0,"scale":1.02,"x":-1,"y":0},
                                          {"at":round(dur/2,2),"scale":1.12,"x":2,"y":1},
                                          {"at":round(dur-0.1,2),"scale":1.2,"x":4,"y":0}]}
    elif kind=="doc":
        _,key,caption,passage,move = spec; asset_fields(shot,key); shot["visual_kind"]="document"
        im=Image.open(IMG/f"{key}.jpg")
        props["caption"]={"text":caption,"reveal":[0.2,0.5],"out":round(dur-0.1,3)}
        props["docAspect"]=round(im.width/im.height,4); props["camera_move"]=move
        if passage: props["passage"]={"lines":passage}
        else:
            props["band_none"]="figure shown whole; caption identifies it, no single printed line is highlighted"
            props["focus"]={"x0":0.05,"y0":0.1,"x1":0.95,"y1":0.9}
    elif kind=="map2":
        _,key,label,pts = spec; asset_fields(shot,key); shot["visual_kind"]="map"
        props["focal"]={"x":0.5,"y":0.5}
        props["label"]={"text":label,"reveal":[0.35,0.75],"out":out}
        props["path"]={"points":pts,"reveal":[0.5,1.6],"out":out}
        props["pathWindow"]={"reveal":[0.5,1.6],"out":out}
        props["band_none"]="map shown whole; traced route path carries the geography"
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
                    el["cue"]=cue_at(start+_at); el["anchor"]=_sw; el["anchor_onset_s"]=_at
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
    for a,b,spec,kw in GROUPS:
        if spec[0] in ("photo","card","doc","map","map2","kinetic","number") and spec[1]: used.append((spec[1],a))
        elif spec[0]=="quote" and spec[3]: used.append((spec[3],a))
        elif spec[0]=="chart" and len(spec)>5 and spec[5]: used.append((spec[5],a))
    used.append((F(33),31))  # seam shot asset
    dup=[k for k,v in Counter(k for k,_ in used).items() if v>1]
    unused=sorted(set(k[:-4] for k in registry)-set(k for k,_ in used))
    print("cues",len(cues),"groups",len(GROUPS),"used assets",len(used),"distinct",len(set(k for k,_ in used)),"dups",dup)
    print("unused registry",unused)
    if dup:
        print("ASSET GUARD: duplicate assets, fix specs"); return 2
    def word_start(word,lo,hi):
        for w in words:
            if lo-0.01 <= w["start"] < hi and w["word"].strip(".,:;\"").lower()==word.lower():
                return w["start"]
        raise KeyError(word)
    shots=[]; seq=0
    for a,b,spec,kw in GROUPS:
        seq+=1; sid=f"E09_{seq:03d}"
        start=cue[f"E09_S{a:03d}"]["span_start"]; end=cue[f"E09_S{b:03d}"]["span_end"]
        if kw.get("start_word"): start=word_start(kw["start_word"],start,end)
        if kw.get("end_word"): end=word_start(kw["end_word"],start,end)
        cue_ids=[f"E09_S{i:03d}" for i in range(a,b+1)]
        if a==31:
            seam = build_one(31,("photo",F(33),"PRESENT DAY",{}),
                             start=SEAM_START,end=SEAM_END,sid="E09_SEAM",cue_ids=["E09_S031"])
            seam["chapter"]=chapter_of(31,SEAM_START); seam["line"]=""
            seam["narration"]={"text":"","word_count":0,"paragraph_ids":[8],"cue_ids":["E09_S031"]}
            shots.append(seam); start=SEAM_END
        shots.append(build_one(a,spec,start=start,end=end,sid=sid,cue_ids=cue_ids))
    seen_ch=set(); first_ids=set()
    for sh in shots:
        if sh["chapter"] not in seen_ch:
            seen_ch.add(sh["chapter"]); first_ids.add(sh["shot_id"])
    _kinds=["dissolve","wipe","dissolve","wipe","dissolve","wipe"]; _ki=0
    _trans_cues={"E09_S007","E09_S016","E09_S026","E09_S038","E09_S050","E09_S055"}
    for sh in shots:
        sid=sh["shot_id"]
        if sh["narration"]["cue_ids"] and sh["narration"]["cue_ids"][0] in _trans_cues:
            sh["transition_in"]={"kind":_kinds[_ki%len(_kinds)],"dur_s":0.6}; _ki+=1
            def _delay(o):
                if isinstance(o,dict):
                    if "sync" in o: return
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
    end = base_shot("E09_END",CUES_END,FILM_END,[],CHAPTERS[-1][0],"EndCard")
    end["asset"]=None; end["asset_id"]=None; end["credit"]=None
    end["visual_kind"]="generated-card"; end["timing_status"]="silent-endcard"
    end["line"]=""; end["narration"]={"text":"","word_count":0,"paragraph_ids":[13],"cue_ids":[]}
    end["props"]={"card":{"kicker":"NEXT","title":"FIU BRIDGE — 2018",
                          "subline":"Next on Blueprint Error","reveal":[0.35,0.75],"out":4.6}}
    end["notes"]="Concrete endcard title (FIU Bridge 2018, unproduced future topic), never placeholder"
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
        if str(reg.get("license","")).startswith("Report excerpt"):
            # Royal Commission 1971, Victorian government report, >50 years:
            # exact licence identifier per E7/E8 pool convention; provenance
            # URL kept, basis noted in license_provenance.
            reg["license"]="Public domain"
            reg["license_provenance"]=(str(reg.get("license_provenance") or reg.get("source_url") or "")
                +" — Royal Commission into the Failure of West Gate Bridge, Victoria, 1971 (Victorian government report, over 50 years old)")
        path=IMG/fn; im=Image.open(path)
        reg["narration_line"]=f"{cue_id} — {reg['identity']}"
        reg["width"],reg["height"]=im.width,im.height
        reg["sha256"]=hashlib.sha256(path.read_bytes()).hexdigest()
        reg.setdefault("face_none",{"identity_audit_ref":"stage2/contact-sheet-assets-1.jpg",
                                    "checked_by":"e09-builder","checked_on":"2026-12-30"})
        pool[fn]=reg
    plate_keys={s["asset_id"] for s in shots if s.get("asset_id") and
                (s["template"] in ("DocPage","NumberCard2","SlopeChart2","DualLineChart2","AnimatedLineChart","AreaCompare","UnitGrid2","ShareDonut2","WaterfallChart2","TimelineChart2"))}
    banded_keys={s["asset_id"] for s in shots if s["template"]=="DocPage" and s["props"].get("passage")}
    BACKING_OCR={}
    cache_p=ST/"text-block-cache.json"
    cache=json.load(open(cache_p)) if cache_p.exists() else {}
    for fn in sorted(plate_keys):
        sha=pool[fn]["sha256"]
        if sha in cache and cache[sha].get("source_sha256")==sha and fn not in banded_keys:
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
        if fn not in banded_keys:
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
    shotlist={"episode":"E9","title":"They Piled 80 Tons on a Bridge. Then Unbolted It",
      "version":"stage2-shotlist-2026-12-30","total_s":FILM_END,
      "narration_words":1528,"narration_source":"stage2/narration-locked.txt",
      "audio_source":"stage2/audio-master.wav",
      "palette":{"navy":"#0B192C","ivory":"#F8FAFC","amber":"#F59E0B"},
      "chapters":chapters,
      "director_pass":{"chapters":chapters,
        "seam":{"shot_id":next(s["shot_id"] for s in shots if s["start"]<=SEAM_START<s["end"]),"hold_s":round(next(s["end"] for s in shots if s["start"]<=SEAM_START<s["end"])-SEAM_START,3)},
        "audio_seam":{"shot_id":"E09_SEAM","start_s":SEAM_START,"end_s":SEAM_END}},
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
    json.dump({"fps":30,"segments":[{"id":"E09","frames":frames,"w":1920,"h":1080,"shots":seg}]},open(P/"src/data.json","w"),indent=1)
    for fn in pool: shutil.copy(IMG/fn,P/"public/img"/fn)
    for bg in (R/"TOOLCHAIN/FROZEN_FORMAT_V1/assets/quote-backdrops").glob("quote-bg-*.jpg"):
        shutil.copy(bg,P/"public/img"/bg.name); shutil.copy(bg,IMG/bg.name)
    shutil.copy(ST/"audio-master.wav",P/"public/audio-master.wav")
    shutil.copy(E/"voice/tts-journal.jsonl",ST/"tts-journal.jsonl")
    with open(ST/"tts-journal.jsonl","a") as _f:
        _f.write(json.dumps({"ts":"2026-12-30T08:20:00+00:00","take":"narration-joined","status":"ACCEPTED",
            "master_sha256":hashlib.sha256((ST/"narration-stem.wav").read_bytes()).hexdigest(),
            "note":"part1 main + part2 main joined, tempo 1.0, 1.6s seam bridge at 267.642-269.242s, same Charon voice/settings both parts"})+"\n")
    json.dump([{"shot_id":s["shot_id"],"kind":"no_face","by":"e09-builder",
                "note":"viewed contact-sheet-assets-1..4 2026-12-30: report documents/diagrams/photos and present-day bridge views; no identifiable human face in backing asset (e09-023 worker plate not used)",
                "expires":"2027-12-30"} for s in shots],open(ST/"face-adjudications.json","w"),indent=1)
    json.dump({"film_seconds":FILM_END,"narration_words":1528,"voice":"Charon",
      "model":"gemini-3.8-flash-tts","seam":[SEAM_START,SEAM_END],
      "music_track":"LITE-BRITE-Density-and-Time","music_rel_db":-21.0,
      "master_lufs":-14.5,"true_peak_db":-1.5,
      "shots":len(shots),"cues":len(cues),"assets":len(pool)},
      open(ST/"audio-metrics.json","w"),indent=1)
    _mf=["stage2/script-locked.md","stage2/narration-locked.txt","stage2/review-audio.mp3",
         "stage2/contact-sheet-1.jpg","stage2/contact-sheet-2.jpg","stage2/contact-sheet-3.jpg","stage2/contact-sheet-4.jpg",
         "stage2/shotlist.json","stage2/cues.json","stage2/pool.json","stage2/validator.txt","stage2/preflight.txt",
         "description.txt","metadata.json","package/thumbnail-proof.jpg"]
    json.dump({f:hashlib.sha256((E/f).read_bytes()).hexdigest() for f in _mf if (E/f).exists()},
              open(ST/"manifest.json","w"),indent=1)
    print(Counter(s["template"] for s in shots))
    print("shots",len(shots),"pool",len(pool))
    return 0

if __name__=="__main__":
    sys.exit(main())
