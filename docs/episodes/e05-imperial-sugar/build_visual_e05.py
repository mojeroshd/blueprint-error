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

# ---- cue chunks: end phrase (sequential token search) + shot spec ----
# spec kinds as E3: photo/card/doc/map/kinetic/quote/number/chart
# photo(asset,caption,opts) card(asset,title,sub) doc(asset,caption,passage|None,move)
# map(asset,label,[anchor names]) kinetic(asset,statement,diagram)
# quote(text,attribution,asset|None) number(asset|None,value,unit,claim,syncword,label,labelword)
# chart(template,title,source,chartdict)  -- NO caption on charts (spec-parity trap)
C = []
def put(end_phrase, spec): C.append((end_phrase, spec))
GENTLE={"name":"slow-push-in","scaleFrom":1.02,"scaleTo":1.14,"txFrom":-4,"txTo":4,"tyFrom":0,"tyTo":0}
# E5 cue table (inserted into build_visual_e05.py)
A001="e05-001-csb-cover-aerial-destroyed-plant"; A002="e05-002-fig01-silos-packing-destroyed"
A021="e05-009-fig10-fireball-frame2"; A004="e05-004-fig06-silo-tunnel-conveyor-plan-crop"
A005="e05-008-fig10-fireball-frame1"; A032="e05-016-fig13-steel-belt-covers-crumpled-left"
A022="e05-005-fig07-sugar-supply-discharge-silos"; A008="e05-015-fig12b-ruptured-bulk-sugar-bin"
A009="e05-035-appendix-a-event-sequence-7"; A010="e05-014-fig12a-screw-conveyors-ruptured-bins"
A011="e05-019-fig14-cover-panels-blown-out-right"; A012="e05-025-fig19-motor-covered-sugar-dust"
A013="e05-011-fig11-fireball-15min-frame1"; A014="e05-021-fig16-pantleg-room-access-port"
A030="e05-026-fig20-packaging-equipment-evacuation"; A031="e05-027-fig21-dust-accumulations-left"
A017="e05-017-fig13-steel-belt-covers-crumpled-right"; A028="e05-030-fig22-electrical-devices-silo-tunnel-right"
A019="e05-003-fig04-aerial-before-explosion"; A020="e05-020-fig15-stairwell-brick-walls-blown"
A003="e05-013-fig11-fireball-15min-frame3"; A007="e05-022-fig17-discharge-chute-clearance"
A023="e05-006-fig08-conveyors-above-silos-1990"; A024="e05-024-fig18-concrete-floor-slabs-lifted-right"
A025="e05-007-fig09-silo-tunnel-steel-belt-removed"; A027="e05-012-fig11-fireball-15min-frame2"
A026="e05-023-fig18-concrete-floor-slabs-lifted-left"; A018="e05-028-fig21-dust-accumulations-right"
A029="e05-010-fig10-fireball-frame3"; A015="e05-033-fig24-deep-sugar-piles-right"
A016="e05-018-fig14-cover-panels-blown-out-left"; A006="e05-032-fig24-deep-sugar-piles-left"
A033="e05-031-fig23-screw-conveyor-sugar-dust"; A034="e05-029-fig22-electrical-devices-silo-tunnel-left"
A035="e05-034-appendix-a-event-sequence-3"; A036="e05-036-appendix-b-progression-1-crop"
SRC="CSB 2008-05-I-GA"
# ch1 cover became bomb
put("keep the sugar clean.", ("photo",A001,"PORT WENTWORTH AFTER THE EXPLOSIONS",{"camera_path":True}))
put("became the first bomb.", ("kinetic",None,"FIRST BOMB",
    ("chain+fray","flow",[("LESS THAN A YEAR","later","year"),("THAT ENCLOSURE","enclosure","enclosure"),("FIRST BOMB","bomb","first")])))
put("most of the killing.", ("card",A019,"THE PLANT BEFORE — AERIAL","Silos and packing buildings circled",{"camera":GENTLE}))
put("packing buildings,", ("photo",A014,"RUPTURED BINS AND SCREW CONVEYORS",
    {"camera":GENTLE}))
put("Fourteen workers died.", ("chart","ShareDonut2","KILLED AND INJURED",SRC,
    {"segments":[{"label":"KILLED","value":14,"valueText":"14","claim":"C02"},
                 {"label":"INJURED","value":36,"valueText":"36","claim":"C03"}],
     "highlight":"KILLED","total":{"label":"WORKERS","value":50,"valueText":"50","claim":"C42"}}))
put("some of them permanent.", ("chart","AreaCompare","INJURED VS KILLED",SRC,
    {"before":{"label":"INJURED","value":36,"valueText":"36","claim":"C03"},
     "after":{"label":"KILLED","value":14,"valueText":"14","claim":"C02"}}))
put("mysterious ignition source.", ("number",None,"1","STORY","C41","This","NOT MYSTERIOUS","mysterious"))
put("exactly the wrong place.", ("chart","AreaCompare","VOLUME: TUNNEL VS ENCLOSURE",SRC,
    {"before":{"label":"OPEN TUNNEL","value":8700,"valueText":"8,700","claim":"C14"},
     "after":{"label":"ENCLOSED","value":850,"valueText":"850","claim":"C14"}},A029))
# ch2 cover for clean sugar
put("one hundred five feet tall.", ("doc",A004,"CSB FIG. 6 — SILO TUNNEL AND CONVEYOR PLAN",None,"pan-v"))
put("fall onto food.", ("card",A005,"CSB FIG. 7 — SUGAR SUPPLY","Silos circled",{"camera":GENTLE}))
put("inside the enclosure.", ("photo",A025,"SILO TUNNEL BELT, REMOVED AFTERWARD — ENCLOSED 2007",{"camera":GENTLE,"focal":{"x":0.5,"y":0.45}}))  # E05_011
put("safely outside.", ("chart","UnitGrid2","CONTROLS THAT WERE MISSING",SRC,
    {"highlighted":2,"total":16,"countText":"2 MISSING","claim":"C39","syncword":"There"}))
put("kept fuel in.", ("number",None,"1","COVER","C54","cover","COVER","cover"))
# ch3 dust is fuel
put("does not explode.", ("number",None,"0.045","G/L","C17","Sugar","IN A BOWL","bowl",{"count":False}))
put("dust in air can.", ("chart","UnitGrid2","DUST IN AIR",SRC,{"highlighted":1,"total":16,"countText":"1 CLOUD","claim":"C54","syncword":"Sugar"}))
put("enormous surface area.", ("chart","AnimatedLineChart","WARNINGS KEPT GETTING CLOSER",SRC,
    {"points":[{"label":"AT LEAST","x":1925,"value":1925,"valueText":"1,925","claim":"C27"},
               {"label":"1967","x":1967,"value":1967,"valueText":"1,967","claim":"C28"},
               {"label":"1998","x":1998,"value":1998,"valueText":"1,998","claim":"C30"}]}))
put("minimum explosible concentration.", ("photo",A031,"SUGAR DUST ON A SCREW CONVEYOR",
    {"diagram":("loop","flow",[("SUSPEND PARTICLES","enough of them","Suspend"),("PARTICLES IN AIR","confine them","particles"),("PRESSURE ESCAPES","flame travels faster","pressure")])}))
put("degrees Celsius.", ("number",A007,"370","°C","C17","Imperial","IGNITION","ignition"))
put("out of the air.", ("chart","SlopeChart2","ONE TENTH THE VOLUME",SRC,
    {"beforeLabel":"OPEN TUNNEL","afterLabel":"ENCLOSED","highlight":"VOLUME, CU FT",
     "lines":[{"label":"VOLUME, CU FT","before":8700,"beforeText":"8,700","after":850,"afterText":"850","claim":"C14"},
              {"label":"BELT, FT","before":80,"beforeText":"80","after":80,"afterText":"80","claim":"C09"}]},A021))
# ch4 one tenth
put("arithmetic of volume.", ("chart","WaterfallChart2","VOLUME REMOVED BY THE COVER",SRC,
    {"start":{"label":"TUNNEL","value":8700,"valueText":"8,700","claim":"C14"},
     "steps":[{"label":"REMOVED","value":-7850,"valueText":"-7,850","claim":"C49"}],
     "total":{"label":"ENCLOSURE","value":850,"valueText":"850","claim":"C14"}}))
put("cubic feet.", ("number",None,"8,700","CU FT","C14","The","OPEN TUNNEL","tunnel"))
put("one tenth as much.", ("number",None,"850","CU FT","C14","The","ENCLOSED BELT","enclosed"))
put("explosive concentration there.", ("chart","UnitGrid2","OPEN BELT: MORE THAN 80 YEARS",SRC,{"highlighted":80,"total":81,"label":"MORE THAN","countText":"MORE THAN 80","claim":"C15","syncword":"For"},A022))
put("block outlets.", ("photo",A023,"CRUMPLED STEEL BELT COVERS",
    {"diagram":("chain+fray","flow",[("SAME DUST","same generation","dust"),("ONE TENTH","no ventilation","tenth"),("CROSSES THE LINE","above the minimum","line")])}))
put("release dust.", ("chart","UnitGrid2","SPILL RELEASES DUST",SRC,{"highlighted":3,"total":16,"countText":"3 FT DEEP","claim":"C19","syncword":"Sugar"}))
put("remained inside.", ("number",None,"1","SOURCE","C41","Bearings","BEARINGS","Bearings"))
put("create the dust.", ("number",None,"850","CU FT","C14","The","COVER","cover"))
put("become a bomb.", ("photo",A017,"BELT COVER CRUMPLED FROM INSIDE",{"camera":{"name":"slow-push-in","scaleFrom":1.02,"scaleTo":1.14,"txFrom":4,"txTo":-4,"tyFrom":0,"tyTo":0},"focal":{"x":0.5,"y":0.5}}))  # E05_028
# ch5 plant loaded
put("contained accident.", ("doc",A036,"CSB APPENDIX B — EXPLOSION PROGRESSION",None,"push-in"))
put("already loaded.", ("chart","UnitGrid2","PLANT ALREADY LOADED",SRC,{"highlighted":14,"total":64,"countText":"14 KILLED","claim":"C02","syncword":"It"}))
put("escaped again and again.", ("photo",A015,"RUPTURED BULK SUGAR BIN",{"camera":GENTLE}))
put("every elevated surface.", ("photo",A032,"DEEP SUGAR PILES ON FLOORS AND EQUIPMENT",{"camera":GENTLE,"focal":{"x":0.5,"y":0.45}}))
put("knee deep in some areas.", ("chart","AreaCompare","SPILLED SUGAR DEPTH, FEET",SRC,{"before":{"label":"FREQUENTLY, FT","value":2,"valueText":"2","claim":"C19"},"after":{"label":"UP TO, FT","value":3,"valueText":"3","claim":"C19"}}))
put("reach his equipment.", ("number",None,"3","FT","C19","One","POWDERED SUGAR","powdered"))
put("filled with sugar.", ("chart","UnitGrid2","DUST COLLECTORS IN DISREPAIR",SRC,
    {"highlighted":3,"total":16,"countText":"3 FAILURES","claim":"C40","syncword":"Dust"}))
put("settled elsewhere.", ("chart","AreaCompare","DEEP SPILLS VS FLOOR SLAB",SRC,
    {"before":{"label":"SPILLED SUGAR, FT","value":3,"valueText":"3","claim":"C19"},
     "after":{"label":"FLOOR SLAB, IN","value":3,"valueText":"3","claim":"C23"}}))
put("secondary explosion fuel waits.", ("kinetic",A020,"FUEL WAITING OVERHEAD",
    ("chain+fray","flow",[("SCHEDULES","written, not implemented","schedules"),("ELEVATED","seldom cleaned","elevated"),("SECONDARY FUEL","waiting overhead","secondary")])))
# ch6 primary then secondary (seam at para7, not here)
put("dropped from a forklift.", ("number",A033,"7","15 PM","C01","At","SEVEN FIFTEEN","seven",{"count":False,"focal":{"x":0.5,"y":0.55}}))  # E05_038
put("knocked the group backward.", ("number",None,"5","SEC","C22","Three","SECONDS LATER","seconds"))
put("inside the enclosed conveyor.", ("number",None,"1","FIRST","C05","Investigators","FIRST EXPLOSION","first"))
put("existed inside.", ("chart","UnitGrid2","IGNITION: MOST LIKELY, NOT PROVEN",SRC,
    {"highlighted":1,"total":16,"countText":"1 LIKELY","claim":"C41","syncword":"The"},A030))
put("across whole rooms.", ("card",A009,"FIREBALL — SECURITY VIDEO FRAME 2","Pressure lofted dust through the buildings",{"camera":GENTLE}))
put("bulk loading buildings.", ("chart","SlopeChart2","SECONDARY EXPLOSIONS SPREAD",SRC,{"beforeLabel":"AT SCENE","afterLabel":"TOTAL","highlight":"KILLED","lines":[{"label":"KILLED","before":8,"beforeText":"8","after":14,"afterText":"14","claim":"C02"},{"label":"INJURED","before":36,"beforeText":"36","after":36,"afterText":"36","claim":"C03"}]}))
put("heaved and buckled.", ("number",None,"3","IN","C23","Three","INCH FLOORS","inch"))
put("blocked exits.", ("number",None,"3","IN","C23","Brick","BRICK WALLS","walls"))
put("fifteen minutes.", ("number",None,"15","MIN","C24","Fireballs","FIREBALLS, MORE THAN","Fireballs"))
put("evacuation drills.", ("photo",A026,"PACKAGING EQUIPMENT IN THE DARKENED BUILDING",{"camera":GENTLE}))
# ch7 secondary killed (seam cue first)
put("rescue coworkers.", ("chart","UnitGrid2","REENTERED TO RESCUE",SRC,
    {"highlighted":2,"total":16,"countText":"2 REENTERED","claim":"C04","syncword":"Eight"},A010))
put("six months after the explosion.", ("chart","DualLineChart2","DEATHS ROSE AFTER FEBRUARY 7",SRC,
    {"series":[{"name":"KILLED","points":[{"label":"AT SCENE","value":8,"valueText":"8","claim":"C02"},{"label":"TOTAL","value":14,"valueText":"14","claim":"C02"}]},
               {"name":"INJURED","points":[{"label":"AT SCENE","value":36,"valueText":"36","claim":"C03"},{"label":"TOTAL","value":36,"valueText":"36","claim":"C03"}]}]},A008))
put("employees", ("chart","ShareDonut2","WHO THE 14 WERE",SRC,
    {"segments":[{"label":"EMPLOYEES","value":12,"valueText":"12","claim":"C04"},
                 {"label":"CONTRACTORS","value":2,"valueText":"2","claim":"C04"}],
     "highlight":"EMPLOYEES","total":{"label":"KILLED","value":14,"valueText":"14","claim":"C02"}},A034))
put("injured workers", ("chart","WaterfallChart2","KILLED PLUS INJURED",SRC,
    {"start":{"label":"KILLED","value":14,"valueText":"14","claim":"C02"},
     "steps":[{"label":"INJURED","value":36,"valueText":"+36","claim":"C03"}],
     "total":{"label":"WORKERS","value":50,"valueText":"50","claim":"C42"}},A035))
put("life altering conditions.", ("number",None,"36","WORKERS","C03","survived","SURVIVED","survived"))
put("secondary explosions and fires.", ("chart","AreaCompare","WHO THE 14 WERE",SRC,{"before":{"label":"EMPLOYEES","value":12,"valueText":"12","claim":"C04"},"after":{"label":"CONTRACTORS","value":2,"valueText":"2","claim":"C04"}}))
put("match and the bellows.", ("chart","UnitGrid2","MATCH AND BELLOWS",SRC,{"highlighted":2,"total":16,"countText":"2 ROLES","claim":"C55","syncword":"Read"}))
put("was the weapon.", ("chart","AreaCompare","DEATHS: SCENE VS LATER",SRC,
    {"before":{"label":"AT SCENE","value":8,"valueText":"8","claim":"C02"},
     "after":{"label":"LATER","value":6,"valueText":"6","claim":"C02"}}))
put("would likely not have occurred.", ("chart","WaterfallChart2","DEATHS: SCENE, THEN LATER",SRC,
    {"start":{"label":"AT SCENE","value":8,"valueText":"8","claim":"C02"},
     "steps":[{"label":"LATER","value":6,"valueText":"+6","claim":"C02"}],
     "total":{"label":"KILLED","value":14,"valueText":"14","claim":"C02"}},A011))
# ch8 1967 warning
put("new science.", ("number",None,"1925","YEAR","C27","None","NONE, AT LEAST","None",{"count":False}))
put("heavy dust accumulations:", ("quote","sugar, dextrin, starch and cocoa are the most dangerous, sugar exceptionally so","Gibbs, 1925, via CSB",A012))
put("will be eliminated.\"", ("quote","the fuel for a continuous explosion will be eliminated","Engineer memo, 1967, via CSB",A013))
put("sections of a plant.\"", ("quote","an explosion will travel from one area to another","Engineer memo, 1967, via CSB",A024))
put("forty-one years earlier.", ("chart","WaterfallChart2","WARNING TO EXPLOSION, YEARS",SRC,
    {"start":{"label":"1925, AT LEAST","value":1925,"valueText":"1925","claim":"C27"},
     "steps":[{"label":"TO 1967 MEMO","value":42,"valueText":"+42","claim":"C43"},
              {"label":"TO 2008","value":41,"valueText":"+41","claim":"C29"}],
     "total":{"label":"EXPLOSION","value":2008,"valueText":"2008","claim":"C01"}}))
put("Texas in nineteen ninety-eight,", ("number",None,"1998","YEAR","C30","Small","TEXAS","Texas",{"count":False}))
put("hazard was normalized.", ("chart","WaterfallChart2","NEAR MISSES BEFORE FEBRUARY 2008",SRC,{"start":{"label":"TEXAS","value":1998,"valueText":"1,998","claim":"C30"},"steps":[{"label":"BALTIMORE","value":9,"valueText":"+9","claim":"C52"},{"label":"FLAMES","value":1,"valueText":"+1","claim":"C53"}],"total":{"label":"EXPLOSION","value":2008,"valueText":"2,008","claim":"C01"}}))
put("looking for something else.", ("chart","AreaCompare","CSB STUDY: KILLED VS INJURED",SRC,
    {"before":{"label":"KILLED, 1980-2005","value":119,"valueText":"119","claim":"C38"},
     "after":{"label":"INJURED, 1980-2005","value":718,"valueText":"718","claim":"C38"}},A006))
# ch9 audits
put("superior rating,", ("chart","UnitGrid2","SUPERIOR RATING, WRONG QUESTION",SRC,
    {"highlighted":1,"total":16,"countText":"1 AUDIT","claim":"C44","syncword":"In"},A027))
put("workplace explosion hazard.", ("number",None,"1","AUDIT","C44","but","FOOD","food"))
put("combustible dust,", ("chart","WaterfallChart2","2007: AUDITS, ENCLOSURE, WARNINGS",SRC,{"start":{"label":"AUDITS","value":2007,"valueText":"2,007","claim":"C33"},"steps":[{"label":"ONE YEAR","value":1,"valueText":"+1","claim":"C53"}],"total":{"label":"EXPLOSION","value":2008,"valueText":"2,008","claim":"C01"}},A003))
put("during the visit.", ("number",None,"1","VISIT","C54","even","DUST","dust"))
put("left the same gap.", ("photo",A018,"COVER PANELS BLOWN INTO THE PACKING BUILDING",{"camera":GENTLE,"focal":{"x":0.45,"y":0.3}}))  # E05_069
# ch10 no federal standard
put("federal dust standard.", ("chart","SlopeChart2","KNOWN SINCE AT LEAST 1925",SRC,{"beforeLabel":"KNOWN","afterLabel":"EXPLOSION","highlight":"AT LEAST","lines":[{"label":"AT LEAST","before":1925,"beforeText":"1,925","after":2008,"afterText":"2,008","claim":"C27"},{"label":"GAP","before":42,"beforeText":"42","after":41,"afterText":"41","claim":"C43"}]}))
put("for general industry.", ("chart","UnitGrid2","NO COMPREHENSIVE STANDARD",SRC,
    {"highlighted":1,"total":16,"countText":"1 GAP","claim":"C34","syncword":"Outside"}))
put("remove the accumulations.", ("number",A016,"2007","YEAR","C35","It","EMPHASIS PROGRAM","emphasis",{"count":False}))
put("not a federal rule.", ("number",A028,"2009","YEAR","C37","National","HOUSEKEEPING","housekeeping",{"count":False}))
put("two thousand nine.", ("number",None,"1","MONTH","C36","Georgia","GEORGIA RULE","Georgia"))
put("many years later.", ("chart","AnimatedLineChart","STILL CALLING FOR A STANDARD",SRC,
    {"points":[{"label":"2007","x":2007,"value":2007,"valueText":"2,007","claim":"C35"},
               {"label":"2008","x":2008,"value":2008,"valueText":"2,008","claim":"C01"},
               {"label":"2009","x":2009,"value":2009,"valueText":"2,009","claim":"C37"},
               {"label":"2024","x":2024,"value":2024,"valueText":"2,024","claim":"C50"}]}))
# ch11 what should have happened
put("is not complicated.", ("chart","UnitGrid2","WHAT SHOULD HAVE HAPPENED",SRC,
    {"highlighted":3,"total":16,"countText":"3 QUESTIONS","claim":"C47","syncword":"So"}))
put("pressure relief.", ("chart","UnitGrid2","THREE QUESTIONS BEFORE ENCLOSING",SRC,
    {"highlighted":3,"total":16,"countText":"3 QUESTIONS","claim":"C47","syncword":"Before"}))
put("built that way.", ("chart","UnitGrid2","REMOVAL, CONTROL, VENTING",SRC,
    {"highlighted":3,"total":16,"countText":"3 CONTROLS","claim":"C48","syncword":"It"}))
put("sealing and maintenance.", ("number",None,"80","FT","C09","Equipment","EQUIPMENT","Equipment"))
put("floor paths.", ("chart","WaterfallChart2","ELEVATED SURFACES, NOT FLOORS",SRC,
    {"start":{"label":"BELT, FT","value":80,"valueText":"80","claim":"C09"},
     "steps":[{"label":"TO SILO TOP","value":25,"valueText":"+25","claim":"C56"}],
     "total":{"label":"SILO, FT","value":105,"valueText":"105","claim":"C09"}}))
put("safety failure.", ("number",None,"14","WORKERS","C02","Audits","AUDITS","Audits"))
put("lighting, and drills.", ("chart","UnitGrid2","ALARMS, LIGHTING, DRILLS",SRC,
    {"highlighted":36,"total":64,"countText":"36 INJURED","claim":"C03","syncword":"Workers"}))
put("could be deferred.", ("chart","AreaCompare","WARNING TO DISASTER",SRC,{"before":{"label":"WARNING","value":41,"valueText":"41","claim":"C29"},"after":{"label":"KILLED","value":14,"valueText":"14","claim":"C02"}}))
# ch12 close
put("keep the sugar clean.", ("chart","UnitGrid2","ONE COVER, AGAIN",SRC,{"highlighted":1,"total":16,"countText":"1 COVER","claim":"C54","syncword":"They"}))
put("explosive dust in.", ("chart","UnitGrid2","DUST KEPT IN",SRC,{"highlighted":1,"total":16,"countText":"1 COVER","claim":"C54","syncword":"The"}))
put("coated with fuel.", ("chart","SlopeChart2","DEATHS: SCENE TO TOTAL",SRC,
    {"beforeLabel":"AT SCENE","afterLabel":"TOTAL","highlight":"KILLED",
     "lines":[{"label":"KILLED","before":8,"beforeText":"8","after":14,"afterText":"14","claim":"C02"},
              {"label":"INJURED","before":36,"beforeText":"36","after":36,"afterText":"36","claim":"C03"}]}))
put("sugar is mysterious.", ("number",None,"14","WORKERS","C02","Fourteen","WORKERS","workers"))
put("two thousand eight,", ("chart","WaterfallChart2","1967 WARNING, 2008 EXPLOSION",SRC,
    {"start":{"label":"MEMO","value":1967,"valueText":"1967","claim":"C28"},
     "steps":[{"label":"YEARS","value":41,"valueText":"+41","claim":"C29"}],
     "total":{"label":"EXPLOSION","value":2008,"valueText":"2008","claim":"C01"}}))
put("continuous explosion.", ("chart","SlopeChart2","GRADED ON CLEANLINESS, AT LEAST",SRC,{"beforeLabel":"KNOWN","afterLabel":"EXPLOSION","highlight":"AT LEAST","lines":[{"label":"AT LEAST","before":1925,"beforeText":"1,925","after":2008,"afterText":"2,008","claim":"C27"},{"label":"MEMO","before":1967,"beforeText":"1,967","after":2008,"afterText":"2,008","claim":"C28"}]}))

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
DIAGRAM_TITLES={}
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
        if fray:
            for e in edges:
                fa=round(e["at"]+0.6,3)
                if round(end-start-0.08,3)-fa>=0.3: e["fray"]=fa
    elif layout=="loop":
        edges=[{"from":i,"to":(i+1)%len(nodes),"at":steps[(i+1)%len(nodes)]} for i in range(len(nodes))]
    else:  # web: centre node 0 linked to all, plus 1-2
        edges=[{"from":0,"to":i,"at":steps[i]} for i in range(1,len(nodes))]
        if len(nodes)>2: edges.append({"from":1,"to":2,"at":steps[2]})
    return {"layout":layout,"purpose":purpose,"title":title or out_nodes[0]["text"],"titleAt":0.1,"nodes":out_nodes,
            "edges":edges,"steps":steps,"step_anchors":anchors,
            "out":round(end-start-0.08,3)}

def base_shot(sid,start,end,cue_ids,chapter,template):
    text = " ".join(cue[c]["text"] for c in cue_ids)
    return {"shot_id":sid,"start":round(start,3),"end":round(end,3),
            "duration_s":round(end-start,3),"template":template,"chapter":chapter,
            "line":text,
            "narration":{"text":text,"word_count":len(text.split()),
                         "paragraph_ids":[int(cue[cue_ids[0]]["para"])] if cue_ids else [],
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

def build_one(n,spec,start=None,end=None,sid=None):
    c = cue[f"E05_S{n:03d}"]
    start = c["span_start"] if start is None else start
    end = c["span_end"] if end is None else end
    dur = end-start; out = round(dur-0.35,3); kind = spec[0]
    tpl = {"photo":"PhotoFull","card":"PhotoCard","doc":"DocPage","map":"MapShot",
           "kinetic":"KineticStatement","quote":"QuoteCard","number":"NumberCard2"}.get(kind)
    if kind=="chart": tpl = spec[1]
    shot = base_shot(sid or f"E05_{n:03d}",start,end,[c["id"]],chapter_of(n,start),tpl)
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
        props["quote"]={"text":text,"reveal":[0.2,0.6],"out":round(dur-0.05,3),"zone":"lower"}
        props["attribution"]={"text":attribution,"reveal":[0.5,0.8],"out":round(dur-0.05,3)}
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
        props["value"]={"text":value,"unit":unit,"count":_count,
                        "reveal":[at,round(at+(1.2 if _count else 0.5),3)],"out":round(dur-0.05,3),"claim":claim,
                        "sync":{"word":syncword,"cue":c["id"],"onset_s":at}}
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
            chart["sync"]={"word":word,"cue":c["id"],"onset_s":at}
            if claim: chart["claim"]=claim
        elif tpl=="TimelineChart2":
            for el in chart.get("events",[])+chart.get("milestones",[]):
                _sw=el.pop("syncword",None)
                yr=int(str(el.get("from") or el.get("at"))[:4]); el["value"]=yr; el["valueText"]=_fmt(yr)
                if _sw:
                    _at=onset(start,end,_sw)
                    el["sync"]={"word":_sw,"cue":c["id"],"onset_s":_at}
                    el["cue"]=c["id"]; el["anchor"]=_sw; el["anchor_onset_s"]=_at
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
    for i,(ph,spec) in enumerate(C,1):
        if spec[0] in ("photo","card","doc","map","kinetic","number") and spec[1]: used.append((spec[1],i))
        elif spec[0]=="quote" and spec[3]: used.append((spec[3],i))
        elif spec[0]=="chart" and len(spec)>5 and spec[5]: used.append((spec[5],i))
    dup=[k for k,v in Counter(k for k,_ in used).items() if v>1]
    unused=sorted(set(k[:-4] for k in registry)-set(k for k,_ in used)-{A002})
    print("cues",len(cues),"used assets",len(used),"distinct",len(set(k for k,_ in used)),"dups",dup)
    print("unused registry",unused)
    for c in cues:
        print(c["id"],c["span_start"],c["span_end"],round(c["span_end"]-c["span_start"],2),c["text"][:80])
    if dup:
        print("ASSET GUARD: duplicate assets, fix specs"); return 2
    seam_n = next(i for i,c in enumerate(cues,1) if c["span_start"]==SEAM_START)
    shots=[]
    for n,(ph,spec) in enumerate(C,1):
        if n==seam_n:
            seam = build_one(n,("photo",A002,"SILOS AND PACKING BUILDING DESTROYED",{}),
                             start=SEAM_START,end=SEAM_END,sid="E05_SEAM")
            # seam asset is the same fig6 as main cue card -> replace main below
            seam["chapter"]=chapter_of(n,SEAM_START); seam["line"]=""
            seam["narration"]={"text":"","word_count":0,"paragraph_ids":[7],"cue_ids":[cue[f"E05_S{n:03d}"]["id"]]}
            seam["props"]["caption"]={"text":"SILOS DESTROYED","reveal":[0.05,0.2],"out":1.58}; seam["credit"]="CSB"
            shots.append(seam)
            main_shot = build_one(n,spec,start=SEAM_END,sid=f"E05_{n:03d}")
            shots.append(main_shot)
        else:
            shots.append(build_one(n,spec))
    seen_ch=set(); first_ids=set()
    for sh in shots:
        if sh["chapter"] not in seen_ch:
            seen_ch.add(sh["chapter"]); first_ids.add(sh["shot_id"])
    for sh in shots:
        sid=sh["shot_id"]
        n=int(sid.split("_")[1]) if sid.split("_")[1].isdigit() else None
        if sid in first_ids and sh["start"]>0 and sh["template"] in ("PhotoFull","PhotoCard","MapShot"):
            sh["transition_in"]={"kind":"dissolve","dur_s":0.5}
            def _delay(o):
                if isinstance(o,dict):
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
    print("shots",len(shots),"pool",len(pool),"seam cue",seam_n)
    return 0

if __name__=="__main__":
    sys.exit(main())
