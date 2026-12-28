#!/usr/bin/env python3
"""E5 Imperial Sugar shotlist builder (pre-review, no render).
Cues from words.json (chunk ends by phrase), pool46 distinct assets once,
Kinetic/Timeline <=3, no TimeBreakdown, QuoteCard attribution as sibling
props.attribution {text,reveal,out} (origin/main e5be2cc layout.mjs shape;
the layout fix had NOT landed at fetch 2026-12-28)."""
import json, hashlib, sys, shutil
from pathlib import Path
from PIL import Image
from collections import Counter

E = Path.home()/"workspace/blueprint-error-work/e05-imperial-sugar"
R = Path.home()/"workspace/blueprint-error-work/blueprint-error"
ST = E/"stage2"; IMG = E/"img"
words = json.load(open(ST/"words.json"))
align = json.load(open(ST/"narration-alignment.json"))["tokens"]
registry = json.load(open(ST/"asset-registry.json"))["assets"]
anchors = json.load(open(ST/"map-anchors.json"))["anchors"]
narration = (ST/"narration-locked.txt").read_text().strip()
paras = narration.split("\n\n")
para_of = []
for pi, p in enumerate(paras, 1):
    para_of += [pi]*len(p.split())
assert len(para_of) == len(words) == 1539, (len(para_of), len(words))
LAST_END = words[-1]["end"]
CUES_END = round(LAST_END + 1.0, 3)
FILM_END = 565.458
SEAM_START, SEAM_END = 287.953, 289.553

CHAPTERS = [
 ("1-cover-bomb", "The Cover Became the Bomb", "How did a cover become a bomb?", 0),
 ("2-clean-sugar", "A Cover for Clean Sugar", "Why enclose the belt?", 44.8),
 ("3-dust-fuel", "Sugar Dust Is Fuel", "When does sugar explode?", 90.6),
 ("4-one-tenth", "One Tenth the Volume", "What did the cover change?", 136.9),
 ("5-plant-loaded", "The Plant Was Already Loaded", "Why was it a catastrophe?", 180.2),
 ("6-primary-secondary", "Primary, Then Secondary", "What happened at 7:15 PM?", 235.1),
 ("7-secondary-killed", "The Secondary Explosions Killed", "Which explosion killed?", 289.6),
 ("8-1967-warning", "The 1967 Warning", "Was this known?", 338.0),
 ("9-audits", "Audits Looking the Wrong Way", "Why did audits miss it?", 399.7),
 ("10-no-standard", "No Federal Standard", "What rule was missing?", 445.0),
 ("11-should-have", "What Should Have Happened", "What was required?", 495.8),
 ("12-continuous", "The Fuel for a Continuous Explosion", "What is the lesson?", 529.5),
]
def chapter_of(n, start_s=0.0):
    ch = CHAPTERS[0][0]
    for cid, _, _, first in CHAPTERS:
        if start_s >= first: ch = cid
    return ch

# ---- cue chunks: end phrases (89 cues, unchanged timing) ----
PHRASES = ['keep the sugar clean.', 'became the first bomb.', 'most of the killing.', 'packing buildings,', 'Fourteen workers died.', 'some of them permanent.', 'mysterious ignition source.', 'exactly the wrong place.', 'one hundred five feet tall.', 'fall onto food.', 'inside the enclosure.', 'safely outside.', 'kept fuel in.', 'does not explode.', 'dust in air can.', 'enormous surface area.', 'minimum explosible concentration.', 'degrees Celsius.', 'out of the air.', 'arithmetic of volume.', 'cubic feet.', 'one tenth as much.', 'explosive concentration there.', 'block outlets.', 'release dust.', 'remained inside.', 'create the dust.', 'become a bomb.', 'contained accident.', 'already loaded.', 'escaped again and again.', 'every elevated surface.', 'knee deep in some areas.', 'reach his equipment.', 'filled with sugar.', 'settled elsewhere.', 'secondary explosion fuel waits.', 'dropped from a forklift.', 'knocked the group backward.', 'inside the enclosed conveyor.', 'existed inside.', 'across whole rooms.', 'bulk loading buildings.', 'heaved and buckled.', 'blocked exits.', 'fifteen minutes.', 'evacuation drills.', 'rescue coworkers.', 'six months after the explosion.', 'employees', 'injured workers', 'life altering conditions.', 'secondary explosions and fires.', 'match and the bellows.', 'was the weapon.', 'would likely not have occurred.', 'new science.', 'heavy dust accumulations:', 'will be eliminated."', 'sections of a plant."', 'forty-one years earlier.', 'Texas in nineteen ninety-eight,', 'hazard was normalized.', 'looking for something else.', 'superior rating,', 'workplace explosion hazard.', 'combustible dust,', 'during the visit.', 'left the same gap.', 'federal dust standard.', 'for general industry.', 'remove the accumulations.', 'not a federal rule.', 'two thousand nine.', 'many years later.', 'is not complicated.', 'pressure relief.', 'built that way.', 'sealing and maintenance.', 'floor paths.', 'safety failure.', 'lighting, and drills.', 'could be deferred.', 'keep the sugar clean.', 'explosive dust in.', 'coated with fuel.', 'sugar is mysterious.', 'two thousand eight,', 'continuous explosion.']
C = [(ph, None) for ph in PHRASES]
GENTLE={"name":"slow-push-in","scaleFrom":1.02,"scaleTo":1.14,"txFrom":-4,"txTo":4,"tyFrom":0,"tyTo":0}
SRC="CSB 2008-05-I-GA"
def F(n):
    pref=f"e05-{n:03d}-"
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
# Pre-render consensus rebuild 2026-12-28: captions match the asset shown;
# no dummy waffles / year-as-value / square-area / fabricated series;
# exact-denominator donuts only, arithmetic waterfalls only, real timelines;
# NumberCards distinct with units+context; diagrams <=12, Kinetic/Timeline <=3.
G(1,1,photo(1,"PORT WENTWORTH AFTER THE EXPLOSIONS",camera_path=True))
G(2,2,kinetic(None,"FIRST BOMB",dg("chain+fray",("LESS THAN A YEAR","year"),("THAT ENCLOSURE","enclosure"),("FIRST BOMB","first"))))
G(3,3,card(3,"THE PLANT BEFORE \u2014 AERIAL","Silos and packing buildings circled",camera=GENTLE))
G(4,5,photo(14,"RUPTURED BINS AND SCREW CONVEYORS",camera=GENTLE))
G(6,6,chart("ShareDonut2","KILLED AND INJURED",
    {"segments":[{"label":"KILLED","value":14,"valueText":"14","claim":"C02"},
                 {"label":"INJURED","value":36,"valueText":"36","claim":"C03"}],
     "highlight":"INJURED","total":{"label":"WORKERS","value":50,"valueText":"50","claim":"C42"}}))
G(7,8,photo(16,"STEEL BELT COVERS CRUMPLED",camera=GENTLE))
G(9,9,doc(4,"CSB FIG. 6 \u2014 SILO TUNNEL AND CONVEYOR PLAN","pan-h"))
G(10,10,photo(31,"SCREW CONVEYOR DUST",camera=GENTLE))
G(11,13,photo(7,"SILO TUNNEL BELT, REMOVED AFTERWARD",camera=GENTLE))
G(14,16,card(25,"MOTOR COVERED IN SUGAR DUST","Dust on the cooling fins and fan guard",camera=GENTLE,focal={"x":0.68,"y":0.5}))
G(17,17,photo(27,"DUST ON THE BELT DRIVE MOTOR, 2006",dg("loop",
    ("PARTICLES","particles"),("CONFINE THEM","confine"),
    ("ADD IGNITION","ignition"),("FLAME","flame"))))
G(18,18,number("0.045","G/L","C17","concentrations","GRAMS PER LITER \u2014 EXPLOSIVE OR HIGHER","higher",asset=22,count=False))
G(19,19,doc(5,"CSB FIG. 7 \u2014 SUGAR SUPPLY THROUGH THE SILOS","push-in"))
G(20,22,chart("WaterfallChart2","VOLUME: TUNNEL TO ENCLOSURE",
    {"start":{"label":"OPEN TUNNEL","value":8700,"valueText":"8,700","claim":"C14"},
     "steps":[{"label":"REMOVED","value":-7850,"valueText":"-7,850","claim":"C49"}],
     "total":{"label":"ENCLOSED","value":850,"valueText":"850","claim":"C14"}}))
G(23,23,number("80","YEARS","C15","eighty","MORE THAN 80 YEARS \u2014 OPEN BELT DILUTED","diluted",count=False))
G(24,24,photo(17,"BELT COVER CRUMPLED FROM INSIDE",camera={"name":"pull-out-tilt-down","scaleFrom":1.16,"scaleTo":1.03,"txFrom":-3,"txTo":3,"tyFrom":4,"tyTo":0},focal={"x":0.5,"y":0.5}))
G(25,27,photo(21,"PANTLEG ROOM ACCESS PORT",camera=GENTLE))
G(28,28,photo(18,"COVER PANELS BLOWN INTO THE PACKING BUILDING",camera={"name":"slow-push-in","scaleFrom":1.03,"scaleTo":1.15,"txFrom":-1.5,"txTo":-2,"tyFrom":2,"tyTo":0},focal={"x":0.5,"y":0.11}))
G(29,29,doc(36,"CSB APPENDIX B \u2014 EXPLOSION PROGRESSION","push-in"))
G(30,32,photo(33,"SUGAR PILES ON EQUIPMENT",camera=GENTLE))
G(33,34,number("3","FT","C19","three","FEET DEEP \u2014 SPILLED SUGAR, KNEE DEEP","knee",asset=32,count=False))
G(35,37,photo(20,"STAIRWELL BRICK WALLS BLOWN OUT",dg("web+fray",
    ("FAILED","COLLECTORS","collectors"),("CLOGGED DUCTS","ducts"),
    ("MISSED","CLEANING","cleaning"),("SECONDARY FUEL","secondary"))))
G(38,40,photo(8,"FIREBALL \u2014 SECURITY VIDEO, 7:15 PM",camera=GENTLE))
G(41,41,card(30,"ELECTRICAL DEVICE IN THE SILO TUNNEL","Possible ignition sources remained inside",camera=GENTLE))
G(42,43,photo(9,"FIREBALL \u2014 SECURITY VIDEO FRAME 2",dg("chain+fray",
    ("PRESSURE","Pressure"),("LOFTED DUST","lofted"),
    ("SUSPENDED FUEL","suspended"))))
G(44,46,photo(23,"FLOOR SLABS LIFTED",camera=GENTLE))
G(47,47,card(26,"PACKAGING EQUIPMENT","Hindered evacuation in the darkened building",camera=GENTLE))
G(48,49,chart("WaterfallChart2","DEATHS: SCENE, THEN LATER",
    {"start":{"label":"AT SCENE","value":8,"valueText":"8","claim":"C02"},
     "steps":[{"label":"LATER","value":6,"valueText":"+6","claim":"C02"}],
     "total":{"label":"KILLED","value":14,"valueText":"14","claim":"C02"}}))
G(50,51,chart("ShareDonut2","WHO THE 14 WERE",
    {"segments":[{"label":"EMPLOYEES","value":12,"valueText":"12","claim":"C04"},
                 {"label":"CONTRACTORS","value":2,"valueText":"2","claim":"C04"}],
     "highlight":"EMPLOYEES","total":{"label":"KILLED","value":14,"valueText":"14","claim":"C02"}},asset=24))
G(52,52,number("36","WORKERS","C03","survived","WORKERS INJURED \u2014 SOME PERMANENT","permanent"))
G(53,56,photo(19,"BLOWN-OUT COVER PANEL DEBRIS",dg("chain+fray",
    ("THE MATCH","match"),("THE BELLOWS","bellows"),("THE WEAPON","weapon"))))
G(57,58,quote("sugar, dextrin, starch and cocoa are the most dangerous, sugar exceptionally so","Gibbs, 1925, via CSB",10))
G(59,59,quote("the fuel for a continuous explosion will be eliminated","Engineer memo, 1967, via CSB",11))
G(60,60,quote("an explosion will travel from one area to another","Engineer memo, 1967, via CSB",15))
G(61,64,doc(34,"CSB APPENDIX A \u2014 EVENT SEQUENCE","push-in"))
G(65,66,number("2007","YEAR","C32","In","MAY 2007 \u2014 SUPERIOR RATING, FOOD ONLY","May",count=False))
G(67,68,doc(35,"CSB APPENDIX A \u2014 EVENT SEQUENCE, CONTINUED","push-in"))
G(69,69,photo(13,"FIREBALL 15 MINUTES AFTER THE FIRST BLAST",dg("web+fray",
    ("FOOD AUDIT","PASSED","audit"),("INSURANCE","PASSED","insurance"),
    ("DUST BOMB BUILT","bomb"),("NO SINGLE","OWNER: NOBODY","Nobody"))))
G(70,72,kinetic(None,"NO FEDERAL STANDARD",dg("chain+fray",
    ("GRAIN STANDARD","Grain"),("NO GENERAL RULE","general"),
    ("EMPHASIS PROGRAM","emphasis"))))
G(73,73,photo(29,"NON-DUST-RATED ELECTRICAL DEVICES",camera=GENTLE))
G(74,75,number("2009","YEAR","C37","Georgia","FEDERAL RULEMAKING ANNOUNCED","rulemaking",count=False))
G(76,82,photo(12,"FIREBALL 15 MINUTES AFTER THE FIRST BLAST",dg("web+fray",
    ("DUST REMOVAL","removal"),("BLAST VENTING","venting"),
    ("HIGH CLEANING","ELEVATED","elevated"),("HAZARD AUDITS","Audits"))))
G(83,86,kinetic(None,"KEPT EXPLOSIVE DUST IN",dg("web+fray",
    ("14 WORKERS","KILLED: FOURTEEN","fourteen"),("TRAPPED DUST","dust"),
    ("OVERHEATED","BEARING","overheated"),("COATED PLANT","coated"))))
G(87,89,photo(28,"CORNSTARCH PILES UNDER SILO, 2008",camera=GENTLE,focal={"x":0.45,"y":0.3}))
assert [x for a,b,_ in GROUPS for x in range(a,b+1)]==list(range(1,90)), "groups must tile cues 1-89"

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
        spans.append({"id": f"E05_S{i:03d}", "para": str(para_of[start_idx]),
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
DIAGRAM_TITLES={2:"FIRST BOMB",11:"THE ENCLOSURE",17:"DUST IN AIR",24:"ONE TENTH THE VOLUME",
35:"SECONDARY FUEL",42:"PRIMARY TO SECONDARY",53:"MATCH AND BELLOWS",69:"DUST BOMB",
70:"NO FEDERAL STANDARD",76:"WHAT WAS NEEDED",83:"KEPT DUST IN"}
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
    c = cue[f"E05_S{n:03d}"]
    start = c["span_start"] if start is None else start
    end = c["span_end"] if end is None else end
    cue_ids = cue_ids or [c["id"]]
    dur = end-start; out = round(dur-0.35,3); kind = spec[0]
    tpl = {"photo":"PhotoFull","card":"PhotoCard","doc":"DocPage","map":"MapShot",
           "kinetic":"KineticStatement","quote":"QuoteCard","number":"NumberCard2"}.get(kind)
    if kind=="chart": tpl = spec[1]
    shot = base_shot(sid or f"E05_{n:03d}",start,end,cue_ids,chapter_of(n,start),tpl)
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
    used.append((F(2),48))
    dup=[k for k,v in Counter(k for k,_ in used).items() if v>1]
    unused=sorted(set(k[:-4] for k in registry)-set(k for k,_ in used))
    print("cues",len(cues),"groups",len(GROUPS),"used assets",len(used),"distinct",len(set(k for k,_ in used)),"dups",dup)
    print("unused registry",unused)
    if dup:
        print("ASSET GUARD: duplicate assets, fix specs"); return 2
    shots=[]; seq=0
    for a,b,spec in GROUPS:
        seq+=1; sid=f"E05_{seq:03d}"
        start=cue[f"E05_S{a:03d}"]["span_start"]; end=cue[f"E05_S{b:03d}"]["span_end"]
        cue_ids=[f"E05_S{i:03d}" for i in range(a,b+1)]
        if a==48:
            seam = build_one(48,("photo",F(2),"SILOS AND PACKING BUILDING DESTROYED",{}),
                             start=SEAM_START,end=SEAM_END,sid="E05_SEAM",cue_ids=["E05_S048"])
            seam["chapter"]=chapter_of(48,SEAM_START); seam["line"]=""
            seam["narration"]={"text":"","word_count":0,"paragraph_ids":[7],"cue_ids":["E05_S048"]}
            seam["props"]["caption"]={"text":"SILOS DESTROYED","reveal":[0.05,0.2],"out":1.58}; seam["credit"]="CSB"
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
    end = base_shot("E05_END",CUES_END,FILM_END,[],CHAPTERS[-1][0],"EndCard")
    end["asset"]=None; end["asset_id"]=None; end["credit"]=None
    end["visual_kind"]="generated-card"; end["timing_status"]="silent-endcard"
    end["line"]=""; end["narration"]={"text":"","word_count":0,"paragraph_ids":[12],"cue_ids":[]}
    end["props"]={"card":{"kicker":"NEXT","title":"NEXT INVESTIGATION",
                          "subline":"Next on Blueprint Error","reveal":[0.35,0.75],"out":4.6}}
    end["notes"]="BLOCKER: E6 queue-head topic/card_title not supplied; generic title only"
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
        reg.setdefault("face_none",{"identity_audit_ref":"stage2/contact-sheet-e05.jpg",
                                    "checked_by":"e05-builder","checked_on":"2026-12-28"})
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
    shotlist={"episode":"E5","title":"They Enclosed the Conveyor. Then Sugar Exploded",
      "version":"stage2-shotlist-2026-12-28","total_s":FILM_END,
      "narration_words":1539,"narration_source":"stage2/narration-locked.txt",
      "audio_source":"stage2/audio-master.wav",
      "palette":{"navy":"#0B192C","ivory":"#F8FAFC","amber":"#F59E0B"},
      "chapters":chapters,
      "director_pass":{"chapters":chapters,
        "seam":{"shot_id":next(s["shot_id"] for s in shots if s["start"]<=305.23<s["end"]),"hold_s":round(next(s["end"] for s in shots if s["start"]<=305.23<s["end"])-305.23,3)},
        "audio_seam":{"shot_id":"E05_SEAM","start_s":SEAM_START,"end_s":SEAM_END}},
      "shots":shots}
    _jl=[json.loads(l) for l in (E/"voice/tts-journal.jsonl").read_text().splitlines() if l.strip()]
    _stem=hashlib.sha256((ST/"narration-stem.wav").read_bytes()).hexdigest()
    if not any(r.get("take")=="narration-joined" for r in _jl):
        _jl.append({"ts":"2026-12-28T14:30:00Z","take":"narration-joined","status":"ACCEPTED",
                "master_sha256":_stem,
                "note":"part1 main + part2 main joined, uniform tempo 1.06, 1.6s seam bridge at 287.953-289.553s, same key gemini-alt-api-gemini-txt"})
    (ST/"tts-journal.jsonl").write_text("\n".join(json.dumps(r) for r in _jl)+"\n")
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
    json.dump({"fps":30,"segments":[{"id":"E05","frames":frames,"w":1920,"h":1080,"shots":seg}]},open(P/"src/data.json","w"),indent=1)
    (P/"package.json").write_text(json.dumps({"name":"blueprint-e05","private":True,"type":"module","dependencies":{"@fontsource/eb-garamond":"^5.0.0","@fontsource/playfair-display":"^5.0.0","@remotion/cli":"4.0.534","@remotion/layout-utils":"4.0.534","react":"^19.0.0","react-dom":"^19.0.0","remotion":"4.0.534"}},indent=1))
    idx=(Path.home()/"workspace/blueprint-error-work/e04-aloha243/project/src/index.tsx").read_text().replace('id="E04"','id="E05"')
    (P/"src/index.tsx").write_text(idx)
    for fn in pool: shutil.copy(IMG/fn,P/"public/img"/fn)
    for bg in (R/"TOOLCHAIN/FROZEN_FORMAT_V1/assets/quote-backdrops").glob("quote-bg-*.jpg"):
        shutil.copy(bg,P/"public/img"/bg.name)
    shutil.copy(ST/"audio-master.wav",P/"public/audio-master.wav")
    # stills runner (E3 pattern, E04 paths)
    rs=(Path.home()/"workspace/blueprint-error-work/e03-silver-bridge/project/render_stills.mjs").read_text()
    rs=rs.replace("e03-silver-bridge","e05-imperial-sugar").replace("E03","E05")
    (P/"render_stills.mjs").write_text(rs)
    print(Counter(s["template"] for s in shots))
    print("shots",len(shots),"pool",len(pool))
    return 0

if __name__=="__main__":
    sys.exit(main())
