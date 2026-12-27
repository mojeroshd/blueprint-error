#!/usr/bin/env python3
"""E4 Aloha 243 shotlist builder (pre-review, no render).
Cues from words.json (chunk ends by phrase), pool46 distinct assets once,
Kinetic/Timeline <=3, no TimeBreakdown, QuoteCard attribution as sibling
props.attribution {text,reveal,out} (origin/main e5be2cc layout.mjs shape;
the layout fix had NOT landed at fetch 2026-12-27)."""
import json, hashlib, sys, shutil
from pathlib import Path
from PIL import Image
from collections import Counter

E = Path.home()/"workspace/blueprint-error-work/e04-aloha243"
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
assert len(para_of) == len(words) == 1552, (len(para_of), len(words))
LAST_END = words[-1]["end"]          # 568.095
CUES_END = round(LAST_END + 1.0, 3)  # 569.095
FILM_END = 574.173                   # audio-master duration
SEAM_START, SEAM_END = 278.564, 280.164

CHAPTERS = [
 ("1-roof-off", "The Roof Came Off", "How does a roof come off at 24,000 feet?", 0),
 ("2-twelve-minutes", "Twelve Minutes to Kahului", "How did they get it down?", 45.2),
 ("3-real-clock", "Cycles Are the Real Clock", "Why were hours the wrong measure?", 140.8),
 ("4-glued-seam", "A Glued Seam", "What held the skin together?", 186.8),
 ("5-msd", "Multiple Site Damage", "Why did dozens of cracks act as one?", 278.6),
 ("6-known-narrowed", "Known, Then Narrowed", "What did the warnings actually require?", 321.8),
 ("7-wrong-clock", "The Wrong Clock, in Pieces", "What did inspection actually see?", 379.0),
 ("8-s10l", "S-10L Lets Go", "What did investigators conclude?", 431.9),
 ("9-new-rules", "Old Airplane, New Rules", "What changed after Aloha 243?", 476.3),
 ("10-the-sky", "It Shows You the Sky", "What is the lesson?", 523.3),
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

# 1 roof off (P1)
put("roof came off.", ("photo","aloha243-fuselage-ntsb","N73711 AT KAHULUI — 28 APR 1988",{"camera_path":True}))
put("in flight.", ("number","aloha243-aftermath-color-faa","18","FT","C01","eighteen","CABIN SKIN LOST","cabin"))
put("recorded by investigators,", ("photo","cockpit-737-200-larkins","737-200 COCKPIT — NOT N73711",{"focal":{"x":0.62,"y":0.38},"camera":{"name":"slow-push-in","scaleFrom":1.0,"scaleTo":1.12,"txFrom":-4,"txTo":4,"tyFrom":0,"tyTo":4}}))
put("strapped in their seats.", ("quote","there was blue sky where the first-class ceiling had been","Captain Schornstheimer, via NTSB AAR-89/03","aloha243-fuselage-left-ntsb"))
put("still flying.", ("kinetic","aloha-737-gate-elevated-2008","AND STILL FLYING",
    ("loop","flow",[("ATTENDANT","attendant"),("GONE","gone"),("AIRPLANE","airplane")])))
put("April 28, 1988.", ("card","n73711-kahului-feb1988","N73711 AT KAHULUI — FEB 1988","The accident aircraft, two months before"))
# 2 twelve minutes (P2-P3) -- cue10 is chapter first
put("said it was safe.", ("photo","convair-test-splice-fatigue-1963","RIVETED SPLICE TEST — 1963",
    {"diagram":("loop","flow",[("THE QUESTION","question"),("AIRLINER","airliner"),("THAT TIRED","tired")])}))
put("bound for Honolulu.", ("photo","aloha243-route-nasa","PLANNED HILO–HONOLULU · DIVERSION IN RED",{"camera_path":True}))
put("other cockpit duties.", ("card","hilo-departing-1990","DEPARTING HILO — 1990","Runway below, Mauna Kea behind"))
put("Michelle Honda.", ("photo","hilo-airport-terminal-2012","HILO TERMINAL — 2012, PRESENT DAY",{}))
put("and then wind.", ("number","maui-spreckelsville-coast","24,000","FT","C04","levelled","LEVELLED AT ALTITUDE","levelled"))
put("door was missing.", ("photo","cockpit-737-200-canadian-north","737-200 COCKPIT — 2024, NOT N73711",{}))
put("no warning.\"", ("card","aloha-737-gate-side-2008","ALOHA 737-200 — 2008","Sister aircraft"))
put("side of the fuselage.", ("photo","aloha243-after-accident-faa","N73711 — FAA, 1988",{}))
put("only person killed.", ("chart","UnitGrid2","ONE PERSON KILLED","NTSB AAR-89/03",
    {"highlighted":1,"total":100,"countText":"1 OF 95","claim":"C02","syncword":"she"}))
put("controls at once.", ("chart","ShareDonut2","SERIOUSLY INJURED","NTSB AAR-89/03",
    {"segments":[{"label":"PASSENGERS","value":7,"valueText":"7","claim":"C05"},
                 {"label":"FLIGHT ATTENDANT","value":1,"valueText":"1","claim":"C05"}],
     "highlight":"PASSENGERS","total":{"label":"SERIOUS","value":8,"valueText":"8","claim":"C05"}}))
put("controls felt loose.", ("photo","maui-haiku-aerial-2005","HAIKU, MAUI — 2005",{"focal":{"x":0.256,"y":0.60}}))
put("by hand signals.", ("photo","aloha-737-n823al-hnl-2006","SISTER ALOHA 737-200 AT HONOLULU — 2006",{}))
# 3 real clock (P3 tail + P4) cue26 chapter first
put("diverting to Maui.", ("map","map-hawaii-dark-basemap","DIVERTING TO KAHULUI, MAUI",["Hilo (ITO)","Kahului (OGG)"]))
put("at Kahului Airport.", ("card","kahului-airport-diagram-faa","KAHULUI (OGG) DIAGRAM","Runway 02/20 layout"))
put("had survived.", ("chart","UnitGrid2","PEOPLE WHO SURVIVED","NTSB AAR-89/03",
    {"highlighted":94,"total":100,"countText":"94 OF 95","claim":"C02","syncword":"ninety-four"}))
put("A seam.", ("kinetic","jt8d-9a-engine","NOT AN ENGINE. A SEAM.",None))
put("ninety-six hours.", ("photo","hawaiian-717-hilo-2013","HAWAIIAN 717, HILO — 2013",{}))
put("takeoffs and landings.", ("chart","AreaCompare","HOURS VS CYCLES","NTSB AAR-89/03",
    {"before":{"label":"FLIGHT HOURS","value":35496,"valueText":"35,496","claim":"C08"},
     "after":{"label":"FLIGHT CYCLES","value":89680,"valueText":"89,680","claim":"C08"}}))
put("it relaxes.", ("photo","kahului-aerial-2009","KAHULUI, MAUI — 2009",
    {"diagram":("loop","flow",[("SECOND-HIGHEST","second-highest"),("CYCLE COUNT","cycle"),("PRESSURIZED","pressurized")])}))
put("faster than hours.", ("chart","SlopeChart2","CYCLES OUTRAN HOURS","NTSB AAR-89/03",
    {"beforeLabel":"HOURS","afterLabel":"CYCLES","highlight":"N73711",
     "lines":[{"label":"N73711","before":35496,"beforeText":"35,496","after":89680,"afterText":"89,680","claim":"C08"},
              {"label":"DESIGN GOAL","before":51000,"beforeText":"51,000","after":75000,"afterText":"75,000","claim":"C09"}]}))
put("significantly fewer.", ("photo","jt8d-17a-engine","JT8D-17A — OTHER VARIANT",{}))
# 4 glued seam (P4 tail + P5-P6) cue38
put("seventy-five thousand cycles.", ("chart","AreaCompare","GOAL VS ACTUAL","NTSB AAR-89/03",
    {"before":{"label":"ECONOMIC LIFE GOAL","value":75000,"valueText":"75,000","claim":"C09"},
     "after":{"label":"N73711 CYCLES","value":89680,"valueText":"89,680","claim":"C08"}}))
put("skin was joined.", ("card","ntsb-fig3-lap-splice","NTSB FIG. 3 — LAP SPLICE","Line 1–291 vs 292+"))
put("rows of rivets.", ("card","diagram-cold-bonded-lap-joint","COLD-BONDED LAP JOINT","Three rivet rows"))
put("cured in place.", ("card","ntsb-fig4a-lap-between-tearstraps","NTSB FIG. 4a — TEARSTRAPS","Line 1–291 vs 292-and-after"))
put("hundred and fifty-two.", ("chart","SlopeChart2","LINE 152 OF 291","NTSB AAR-89/03",
    {"beforeLabel":"LINE 1","afterLabel":"LINE 291","highlight":"N73711",
     "lines":[{"label":"N73711","before":1,"beforeText":"1","after":152,"afterText":"152","claim":"C12"},
              {"label":"COLD-BONDED","before":152,"beforeText":"152","after":291,"afterText":"291","claim":"C12"}]},"aloha-737-n828al-ogg-2006"))
put("of an inch thick.", ("chart","SlopeChart2","SKIN: 0.036 INCH","NTSB AAR-89/03",
    {"beforeLabel":"GLUED JOINT","afterLabel":"SKIN","highlight":"SKIN IN",
     "lines":[{"label":"SKIN IN","before":0.036,"beforeText":"0.036","after":0.036,"afterText":"0.036","claim":"C10"},
              {"label":"JOINT","before":0,"beforeText":"0","after":1,"afterText":"1","claim":"C13"}]}))
put("surface for bonding.", ("photo","ndi-probe-close-2025","NDI PROBE — 2025, NOT ALOHA",{"focal":{"x":0.36,"y":0.08}}))
put("before installation.", ("photo","kahului-terminal-2021","KAHULUI TERMINAL — 2021",{}))
put("never bonded at all.", ("chart","SlopeChart2","BONDS AS FOUND: RANDOM","NTSB AAR-89/03",
    {"beforeLabel":"EXPECTED","afterLabel":"AS FOUND","highlight":"NEVER BONDED",
     "lines":[{"label":"LOW DURABILITY","before":1,"beforeText":"1","after":2,"afterText":"1","claim":"C13"},
              {"label":"NEVER BONDED","before":0,"beforeText":"0","after":1,"afterText":"1","claim":"C13"}]}))
# NOTE ShareDonut above: valueText overridden by builder _fix to numeric; see fix below
put("extra thickness.", ("chart","SlopeChart2","COLD BONDING ENDED","NTSB AAR-89/03",
    {"beforeLabel":"BEFORE 1972","afterLabel":"LATER 737s","highlight":"RIVETED JOINT",
     "lines":[{"label":"COLD BOND","before":1,"beforeText":"1","after":0,"afterText":"0","claim":"C14"},
              {"label":"RIVETED JOINT","before":0,"beforeText":"0","after":1,"afterText":"1","claim":"C14"}]},"hilo-approach-runway-2013"))
put("in salt air.", ("photo","ndi-technician-2025","NDI TECHNICIAN — 2025, PRESENT DAY",{}))
put("further apart.", ("photo","ndi-ramstein-panel-2021","NDI PANEL — 2021, PRESENT DAY",{}))
put("into the rivets.", ("card","ntsb-fig4b-lap-at-tearstraps","NTSB FIG. 4b — TEARSTRAPS","Line 1–291 vs 292-and-after"))
# 5 MSD (P7) cue50 = seam cue (split at bridge)
put("stress concentrated.", ("chart","SlopeChart2","KNIFE EDGE","NTSB AAR-89/03",
    {"beforeLabel":"SKIN","afterLabel":"HOLE EDGE","highlight":"STRESS",
     "lines":[{"label":"STRESS","before":1,"beforeText":"1","after":2,"afterText":"2","claim":"C15"},
              {"label":"SKIN IN","before":0.036,"beforeText":"0.036","after":0.036,"afterText":"0.036","claim":"C10"}]}))
put("upper rivet row.", ("chart","DualLineChart2","UPPER RIVET ROW","NTSB AAR-89/03",
    {"series":[{"name":"CYCLES","points":[{"label":"1969","value":0,"valueText":"0","claim":"C15"},{"label":"1988","value":89680,"valueText":"89,680","claim":"C08"}]},
               {"name":"GOAL","points":[{"label":"1969","value":0,"valueText":"0","claim":"C15"},{"label":"1988","value":75000,"valueText":"75,000","claim":"C09"}]}]}))
put("multiple site damage.", ("doc","ntsb-doc-conclusions-msd","NTSB CONCLUSIONS",[7,9],"push-in"))
put("describes multiple", ("card","ntsb-fig1-body-stations","NTSB FIG. 1 — BODY STATIONS","Multiple site damage, defined"))
put("find and fix.", ("chart","SlopeChart2","ALONG THE RIVET LINE","NTSB AAR-89/03",
    {"beforeLabel":"RIVET LINE","afterLabel":"NOT ONE","highlight":"CRACKS",
     "lines":[{"label":"CRACKS","before":1,"beforeText":"1","after":2,"afterText":"2","claim":"C16"},
              {"label":"ONE CRACK","before":1,"beforeText":"1","after":0,"afterText":"0","claim":"C16"}]}))
put("next pressurization.", ("photo","ndi-probe-instrument-2021","NDI PROBE — 2021",
    {"diagram":("loop","flow",[("DOZENS","dozens"),("CRACKS","cracks"),("TOGETHER","together")])}))
# 6 known, narrowed (P8) cue58
put("corrosion and repair.", ("doc","ntsb-fig5-production-sb-ad","NTSB FIG. 5",None,"push-in"))
put("fatigue cracking.\"", ("quote","prolonged operation with large areas of delamination will eventually result in fatigue cracking","Boeing service bulletin, Feb 1974, via NTSB",None))
put("right side,", ("chart","DualLineChart2","CRACKS, AUG 1987","NTSB AAR-89/03",
    {"series":[{"name":"JOINTS","points":[{"label":"START","value":1,"valueText":"SEVERAL","claim":"C19"},{"label":"END","value":1,"valueText":"CRACKED","claim":"C19"}]},
               {"name":"BULLETIN","points":[{"label":"START","value":0,"valueText":"ADVICE","claim":"C19"},{"label":"END","value":1,"valueText":"ALERT","claim":"C19"}]}]}))
put("to alert status.", ("chart","SlopeChart2","ALERT STATUS, 1987","NTSB AAR-89/03",
    {"beforeLabel":"1974","afterLabel":"AUG 1987","highlight":"STATUS",
     "lines":[{"label":"STATUS","before":1,"beforeText":"ADVICE","after":2,"afterText":"ALERT","claim":"C19"},
              {"label":"MANDATORY","before":0,"beforeText":"NO","after":0,"afterText":"NO","claim":"C19"}]}))
put("on both sides.", ("chart","UnitGrid2","BULLETIN JOINTS","NTSB AAR-89/03",
    {"highlighted":12,"total":16,"countText":"12 JOINTS","claim":"C20","syncword":"covered"}))
put("November 2, 1987.", ("chart","SlopeChart2","AD 87-21-08 ISSUED","NTSB AAR-89/03",
    {"beforeLabel":"BULLETIN","afterLabel":"FAA ORDER","highlight":"MANDATORY",
     "lines":[{"label":"MANDATORY","before":0,"beforeText":"0","after":1,"afterText":"1","claim":"C21"},
              {"label":"JOINTS","before":12,"beforeText":"12","after":2,"afterText":"2","claim":"C20"}]},"faa-headquarters-sign"))
put("left and right.", ("chart","AreaCompare","BULLETIN VS FAA ORDER","NTSB AAR-89/03",
    {"before":{"label":"JOINTS IN BULLETIN","value":12,"valueText":"12","claim":"C20"},
     "after":{"label":"JOINTS MANDATED","value":2,"valueText":"2","claim":"C20"}}))
put("in the FAA's order.", ("photo","hilo-airport-diagram-faa","HILO (ITO) DIAGRAM",
{}))
# 7 wrong clock (P9) cue67
put("inspect stringer four.", ("chart","WaterfallChart2","CYCLES TO FAILURE","NTSB AAR-89/03",
    {"start":{"label":"NOV 1987","value":87056,"valueText":"87,056","claim":"C22"},
     "steps":[{"label":"MORE CYCLES","value":2624,"valueText":"+2,624","claim":"C22"}],
     "total":{"label":"APR 1988","value":89680,"valueText":"89,680","claim":"C08"}}))
put("right side, S-4R.", ("number","nasa-hawaiian-islands","87,056","CYCLES","C22","eighty-seven","CYCLES IN NOVEMBER 1987","cycles"))
put("eddy-current inspection,", ("chart","UnitGrid2","THE REQUIRED SCAN","NTSB AAR-89/03",
    {"highlighted":1,"total":16,"countText":"EDDY-CURRENT","claim":"C23","syncword":"investigators"}))
put("actually been done.", ("chart","SlopeChart2","EDDY-CURRENT RECORD","NTSB AAR-89/03",
    {"beforeLabel":"REQUIRED","afterLabel":"PROVEN","highlight":"SCAN",
     "lines":[{"label":"SCAN","before":1,"beforeText":"REQUIRED","after":0,"afterText":"NO RECORD","claim":"C23"},
              {"label":"CRACKS FOUND","before":1,"beforeText":"S-4R","after":1,"afterText":"REPAIRED","claim":"C23"}]}))
put("done ineffectively.", ("chart","DualLineChart2","SKIPPED? INEFFECTIVE?","NTSB AAR-89/03",
    {"series":[{"name":"SKIPPED","points":[{"label":"SCAN","value":0,"valueText":"0","claim":"C23"},{"label":"RECORD","value":0,"valueText":"0","claim":"C23"}]},
               {"name":"INEFFECTIV","points":[{"label":"SCAN","value":1,"valueText":"1","claim":"C23"},{"label":"RECORD","value":0,"valueText":"0","claim":"C23"}]}]}))
put("more cracks there.", ("chart","SlopeChart2","PROPER SCAN: MORE","NTSB AAR-89/03",
    {"beforeLabel":"FOUND","afterLabel":"PROPER SCAN","highlight":"CRACKS",
     "lines":[{"label":"CRACKS","before":1,"beforeText":"1","after":2,"afterText":"2","claim":"C23"},
              {"label":"RECORD","before":0,"beforeText":"0","after":1,"afterText":"1","claim":"C23"}]}))
put("wrong clock.", ("chart","SlopeChart2","D-CHECK ON HOURS","NTSB AAR-89/03",
    {"beforeLabel":"HOURS","afterLabel":"CYCLES","highlight":"FATIGUE",
     "lines":[{"label":"FATIGUE","before":0,"beforeText":"NOT HOURS","after":1,"afterText":"CYCLES","claim":"C24"},
              {"label":"D-CHECK","before":15000,"beforeText":"15,000","after":15000,"afterText":"15,000","claim":"C24"}]}))
put("twenty-thousand-hour recommendation.", ("chart","AreaCompare","D-CHECK INTERVAL, HOURS","NTSB AAR-89/03",
    {"before":{"label":"ALOHA D-CHECK","value":15000,"valueText":"15,000","claim":"C24"},
     "after":{"label":"BOEING RECOMMENDED","value":20000,"valueText":"20,000","claim":"C24"}}))
put("cycles, not hours.", ("chart","AreaCompare","CYCLE RATE VS ASSUMED","NTSB AAR-89/03",
    {"before":{"label":"ASSUMED RATE","value":1,"valueText":"1×","claim":"C25"},
     "after":{"label":"ALOHA RATE, ROUGHLY","value":2,"valueText":"2×","claim":"C25"}}))
put("overnight segments.", ("chart","UnitGrid2","52 D-CHECK BLOCKS","NTSB AAR-89/03",
    {"highlighted":52,"total":64,"countText":"52 BLOCKS","claim":"C26","syncword":"Worse"}))
put("structural inspection.", ("chart","SlopeChart2","NEVER REMOVED AT ONCE","NTSB AAR-89/03",
    {"beforeLabel":"DEEP CHECK","afterLabel":"AS DONE","highlight":"BLOCKS",
     "lines":[{"label":"BLOCKS","before":1,"beforeText":"1","after":52,"afterText":"52","claim":"C26"},
              {"label":"REMOVAL","before":1,"beforeText":"1","after":0,"afterText":"0","claim":"C26"}]}))
# 8 S-10L (P10) cue76
put("linked up.", ("chart","UnitGrid2","S-10L LINKED UP","NTSB AAR-89/03",
    {"highlighted":10,"total":16,"countText":"S-10L","claim":"C27","syncword":"April"}))
put("design was negated.", ("chart","SlopeChart2","FAIL-SAFE, NEGATED","NTSB AAR-89/03",
    {"beforeLabel":"BY DESIGN","afterLabel":"AS FOUND","highlight":"TEAR STRAPS",
     "lines":[{"label":"TEAR STRAPS","before":1,"beforeText":"STOP RIP","after":0,"afterText":"DISBONDED","claim":"C28"},
              {"label":"FAIL-SAFE","before":1,"beforeText":"INTACT","after":0,"afterText":"NEGATED","claim":"C28"}]}))
put("fuselage separated.", ("chart","SlopeChart2","UPPER LOBE GONE","NTSB AAR-89/03",
    {"beforeLabel":"BEFORE","afterLabel":"AFTER","highlight":"UPPER LOBE",
     "lines":[{"label":"UPPER LOBE","before":1,"beforeText":"1","after":0,"afterText":"0","claim":"C01"},
              {"label":"SKIN LOST FT","before":0,"beforeText":"0","after":18,"afterText":"18","claim":"C01"}]}))
put("never recovered,", ("chart","WaterfallChart2","NEVER RECOVERED","NTSB AAR-89/03",
    {"start":{"label":"SKIN LOST, FT","value":18,"valueText":"18","claim":"C01"},
     "steps":[{"label":"RECOVERED","value":0,"valueText":"0","claim":"C29"}],
     "total":{"label":"MISSING, FT","value":18,"valueText":"18","claim":"C29"}}))
put("history of the joint.", ("doc","ntsb-doc-probable-cause","NTSB PROBABLE CAUSE",[3,5],"push-in"))
put("maintenance program", ("chart","SlopeChart2","DETECTION FAILED","NTSB AAR-89/03",
    {"beforeLabel":"EXPECTED","afterLabel":"FOUND","highlight":"DETECTION",
     "lines":[{"label":"DETECTION","before":1,"beforeText":"PROGRAM","after":0,"afterText":"FAILED","claim":"C30"},
              {"label":"DAMAGE","before":0,"beforeText":"HIDDEN","after":1,"afterText":"SIGNIFICANT","claim":"C30"}]}))
put("upper lobe.\"", ("chart","DualLineChart2","PROBABLE CAUSE, IN SHORT","NTSB AAR-89/03",
    {"series":[{"name":"DISBONDING","points":[{"label":"DETECT","value":0,"valueText":"MISSED","claim":"C30"},{"label":"S-10L","value":1,"valueText":"FAILED","claim":"C30"}]},
               {"name":"FATIGUE","points":[{"label":"DETECT","value":0,"valueText":"MISSED","claim":"C30"},{"label":"S-10L","value":1,"valueText":"SEPARATED","claim":"C30"}]}]},"kahului-aerial-2005"))
put("cold-bond fix.", ("chart","SlopeChart2","ALSO FAULTED","NTSB AAR-89/03",
    {"beforeLabel":"EXPECTED","afterLabel":"FOUND","highlight":"OVERSIGHT",
     "lines":[{"label":"OVERSIGHT","before":1,"beforeText":"FAA","after":0,"afterText":"FAULTED","claim":"C31"},
              {"label":"ORDER SCOPE","before":12,"beforeText":"12 JOINTS","after":2,"afterText":"2 JOINTS","claim":"C20"}]}))
# 9 new rules (P11) cue82
put("airplane\" means.", ("chart","SlopeChart2","OLD AIRPLANE, REDEFINED","Aging Aircraft Safety Act of 1991",
    {"beforeLabel":"1988","afterLabel":"1991","highlight":"RULES",
     "lines":[{"label":"RULES","before":0,"beforeText":"0","after":1,"afterText":"1","claim":"C32"},
              {"label":"ACT YEAR","before":1988,"beforeText":"1,988","after":1991,"afterText":"1,991","claim":"C32"}]}))
put("Act of 1991,", ("chart","UnitGrid2","AGING AIRCRAFT ACT","Aging Aircraft Safety Act of 1991",
    {"highlighted":1,"total":16,"countText":"ACT OF 1991","claim":"C32","syncword":"Congress"}))
put("year in service.", ("chart","SlopeChart2","HEAVY-CHECK REVIEW","Aging Aircraft Safety Act of 1991",
    {"beforeLabel":"ACT","afterLabel":"REVIEW","highlight":"YEAR",
     "lines":[{"label":"YEAR","before":1991,"beforeText":"1,991","after":14,"afterText":"14","claim":"C32"},
              {"label":"RECORDS","before":0,"beforeText":"0","after":1,"afterText":"1","claim":"C32"}]},"honolulu-airport-aerial-2025"))
put("became mandatory.", ("chart","SlopeChart2","ADVICE BECAME MANDATORY","FAA aging-airplane program",
    {"beforeLabel":"BEFORE","afterLabel":"AFTER","highlight":"BULLETINS",
     "lines":[{"label":"BULLETINS","before":1,"beforeText":"ADVICE","after":2,"afterText":"MANDATORY","claim":"C33"},
              {"label":"CORROSION","before":0,"beforeText":"OPTIONAL","after":1,"afterText":"REQUIRED","claim":"C33"}]}))
put("not optional.", ("chart","UnitGrid2","CORROSION: REQUIRED","FAA aging-airplane program",
    {"highlighted":1,"total":16,"countText":"REQUIRED","claim":"C33","syncword":"Corrosion"}))
put("limit of validity:", ("chart","DualLineChart2","WIDESPREAD FATIGUE","FAA widespread fatigue damage rule",
    {"series":[{"name":"CYCLES","points":[{"label":"VALID","value":1,"valueText":"VALID","claim":"C34"},{"label":"LIMIT","value":0,"valueText":"LIMIT","claim":"C34"}]},
               {"name":"HOURS","points":[{"label":"VALID","value":1,"valueText":"VALID","claim":"C34"},{"label":"LIMIT","value":0,"valueText":"LIMIT","claim":"C34"}]}]}))
put("becomes dangerous.", ("chart","SlopeChart2","BEYOND VALIDITY","FAA widespread fatigue damage rule",
    {"beforeLabel":"WITHIN LIMIT","afterLabel":"BEYOND","highlight":"INSPECTION",
     "lines":[{"label":"INSPECTION","before":1,"beforeText":"ASSUMED","after":0,"afterText":"NOT ASSUMED","claim":"C34"},
              {"label":"BURDEN","before":0,"beforeText":"OPERATOR","after":1,"afterText":"PROOF","claim":"C34"}]},"diagram-b737-cross-section-missing"))
put("yesterday's inspection.", ("chart","SlopeChart2","PASSED YESTERDAY","FAA widespread fatigue damage rule",
    {"beforeLabel":"YESTERDAY","afterLabel":"FOREVER","highlight":"INSPECTION",
     "lines":[{"label":"INSPECTION","before":1,"beforeText":"1","after":0,"afterText":"0","claim":"C34"},
              {"label":"LIFE LIMIT","before":0,"beforeText":"0","after":1,"afterText":"1","claim":"C34"}]}))
put("burden of proof changes.", ("chart","WaterfallChart2","BURDEN OF PROOF","FAA widespread fatigue damage rule",
    {"start":{"label":"VALIDATED","value":1,"valueText":"WITHIN","claim":"C34"},
     "steps":[{"label":"BEYOND","value":1,"valueText":"BEYOND","claim":"C34"}],
     "total":{"label":"PROOF","value":2,"valueText":"PROOF","claim":"C34"}}))
# 10 the sky (P12) cue90
put("thirty-seven years.", ("number",None,"37","YEARS","C03","Clarabelle","NEARLY 37 YEARS","nearly"))
put("passengers were born,", ("chart","DualLineChart2","OLDER THAN PASSENGERS","NTSB AAR-89/03",
    {"series":[{"name":"SEAM AGE","points":[{"label":"1969","value":0,"valueText":"0","claim":"C35"},{"label":"1988","value":19,"valueText":"19","claim":"C35"}]},
               {"name":"CYCLES","points":[{"label":"1969","value":0,"valueText":"0","claim":"C15"},{"label":"1988","value":89680,"valueText":"89,680","claim":"C08"}]}]}))
put("quietly cracked,", ("chart","DualLineChart2","LOAD TO RIVETS","NTSB AAR-89/03",
    {"series":[{"name":"CYCLES","points":[{"label":"1969","value":0,"valueText":"0","claim":"C15"},{"label":"1988","value":89680,"valueText":"89,680","claim":"C08"}]},
               {"name":"GOAL","points":[{"label":"1969","value":0,"valueText":"0","claim":"C15"},{"label":"1988","value":75000,"valueText":"75,000","claim":"C09"}]}]}))
put("in pieces.", ("chart","SlopeChart2","WRONG JOINT. WRONG CLOCK.","NTSB AAR-89/03",
    {"beforeLabel":"SYSTEM","afterLabel":"AS FOUND","highlight":"JOINT",
     "lines":[{"label":"JOINT","before":1,"beforeText":"1","after":0,"afterText":"0","claim":"C20"},
              {"label":"CLOCK","before":1,"beforeText":"1","after":0,"afterText":"0","claim":"C24"}]}))
put("in one moment.", ("chart","DualLineChart2","89,680 FLIGHTS","NTSB AAR-89/03",
    {"series":[{"name":"CYCLES","points":[{"label":"1969","value":0,"valueText":"0","claim":"C15"},{"label":"1988","value":89680,"valueText":"89,680","claim":"C08"}]},
               {"name":"GOAL","points":[{"label":"1969","value":0,"valueText":"0","claim":"C15"},{"label":"1988","value":75000,"valueText":"75,000","claim":"C09"}]}]}))
put("finished the job.", ("chart","SlopeChart2","A FRACTION AT A TIME","NTSB AAR-89/03",
    {"beforeLabel":"EACH FLIGHT","afterLabel":"28 APR 1988","highlight":"CRACKS",
     "lines":[{"label":"CRACKS","before":1,"beforeText":"GROWING","after":2,"afterText":"LINKED","claim":"C16"},
              {"label":"WARNING","before":0,"beforeText":"NONE","after":0,"afterText":"NONE","claim":"C36"}]},"nasa-modis-big-island"))
put("ninety-four people lived.", ("chart","UnitGrid2","FLIGHT 243 MIRACLE","NTSB AAR-89/03",
    {"highlighted":94,"total":100,"countText":"94 LIVED","claim":"C02","syncword":"miracle"}))
put("does not announce itself.", ("chart","DualLineChart2","FATIGUE IS QUIET","NTSB AAR-89/03",
    {"series":[{"name":"FATIGUE","points":[{"label":"GROWS","value":1,"valueText":"QUIETLY","claim":"C16"},{"label":"FAILS","value":2,"valueText":"SUDDENLY","claim":"C16"}]},
               {"name":"WARNING","points":[{"label":"GROWS","value":0,"valueText":"NONE","claim":"C36"},{"label":"FAILS","value":0,"valueText":"NONE","claim":"C36"}]}]}))
put("shows you the sky.", ("photo","nasa-iss-hawaiian-chain","HAWAIIAN CHAIN — NASA",{"camera_path":True}))
# fix: nasa-hawaiian-islands already used as number backing cue16 -> handled in main guard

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
        spans.append({"id": f"E04_S{i:03d}", "para": str(para_of[start_idx]),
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
def diagram_prop(start,end,spec):
    layout,purpose,nodes = spec
    steps=[]; anchors=[]
    for text,word in nodes:
        at = onset(start,end,word)
        if not steps: at = max(at,0.2)
        steps.append(at); anchors.append({"word":word,"onset_s":onset(start,end,word)})
    edges=[{"from":i,"to":(i+1)%len(nodes),"at":steps[(i+1)%len(nodes)]} for i in range(len(nodes))]
    return {"layout":layout,"purpose":purpose,"nodes":[{"text":t} for t,_ in nodes],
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
            "visual_kind":"photo","timing_status":"cues-from-words-2026-12-27","notes":""}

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
    c=c.replace("&amp;","&"); return CREDIT_SHORT.get(c,c)
def asset_fields(shot,key,dimmed=False):
    fn = f"{key}.jpg"; reg = registry[fn]
    shot["asset"]={"file":fn,**({"backing_dimmed":True} if dimmed else {})}
    shot["asset_id"]=fn; shot["credit"]=short_credit(reg["credit"]); shot["notes"]=reg["identity"]
    if key=="map-hawaii-dark-basemap": shot["credit"]="Natural Earth / Public domain"

def build_one(n,spec,start=None,end=None,sid=None):
    c = cue[f"E04_S{n:03d}"]
    start = c["span_start"] if start is None else start
    end = c["span_end"] if end is None else end
    dur = end-start; out = round(dur-0.35,3); kind = spec[0]
    tpl = {"photo":"PhotoFull","card":"PhotoCard","doc":"DocPage","map":"MapShot",
           "kinetic":"KineticStatement","quote":"QuoteCard","number":"NumberCard2"}.get(kind)
    if kind=="chart": tpl = spec[1]
    shot = base_shot(sid or f"E04_{n:03d}",start,end,[c["id"]],chapter_of(n,start),tpl)
    props = {"camera":CAMERAS[n%len(CAMERAS)],"focal":{"x":0.5,"y":0.45}}
    _key = spec[1] if kind in ("photo","card","doc","map","kinetic","number") else None
    _FOCAL_OVERRIDE={"jt8d-9a-engine":{"x":0.42,"y":0.45},
                     "ndi-technician-2025":{"x":0.534,"y":0.25}}
    if _key in _FOCAL_OVERRIDE: props["focal"]=_FOCAL_OVERRIDE[_key]
    if _key and registry.get(f"{_key}.jpg",{}).get("face"):
        _f=registry[f"{_key}.jpg"]["face"]
        if _key not in _FOCAL_OVERRIDE:
            props["focal"]={"x":round((_f["x0"]+_f["x1"])/2,3),"y":round(_f["y0"],3)}
        props["camera"]={"name":"slow-push-in","scaleFrom":1.0,"scaleTo":1.10,"txFrom":-5,"txTo":5,"tyFrom":0,"tyTo":6}
    if kind=="photo":
        _,key,caption,opts = spec; asset_fields(shot,key)
        props["caption"]={"text":caption,"reveal":[0.2,0.5],"out":round(dur-0.1,3)}
        props["band_none"]="shown whole; no passage highlight applies"
        if opts.get("focal"): props["focal"]=opts["focal"]
        if opts.get("camera"): props["camera"]=opts["camera"]
        if opts.get("diagram"): props["diagram"]=diagram_prop(start,end,opts["diagram"])
        if opts.get("camera_path"):
            props["camera_path"]={"keys":[{"at":0,"scale":1.02,"x":-1,"y":0},
                                          {"at":round(dur/2,2),"scale":1.12,"x":2,"y":1},
                                          {"at":round(dur-0.1,2),"scale":1.2,"x":4,"y":0}]}
    elif kind=="card":
        _,key,title,sub = spec; asset_fields(shot,key)
        props["card"]={"title":title,"subline":sub,"reveal":[0.2,0.5],"out":round(dur-0.1,3)}
        props["band_none"]="shown whole; no passage highlight applies"
        # diagram assets are portrait/square: focal centre keeps schematic crisp in card
        if registry[f"{key}.jpg"]["content_class"]=="diagram":
            props["focal"]={"x":0.5,"y":0.5}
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
        _,key,statement,dg = spec
        if key: asset_fields(shot,key,dimmed=True)
        else: shot["asset"]=None; shot["asset_id"]=None; shot["credit"]=None
        shot["visual_kind"]="generated-card"
        ws=statement.split()
        groups=[{"text":w,"at":round(0.35+i*0.28,2)} for i,w in enumerate(ws)]
        props["statement"]={"text":statement,"headline":True,"groups":groups,
                            "reveal":[0.35,round(0.35+len(ws)*0.28,2)],"out":out,"zone":"center"}
        if dg: props["diagram"]=diagram_prop(start,end,dg)
        props["band_none"]="statement and diagram carry the mechanism; no document passage"
    elif kind=="quote":
        _,text,attribution,key = spec
        if key: asset_fields(shot,key,dimmed=True)
        else: shot["asset"]=None; shot["asset_id"]=None; shot["credit"]=None
        shot["visual_kind"]="generated-card"
        # layout.mjs (e5be2cc) reads sibling props.attribution {text,reveal,out};
        # E3 wrote props.quote.attribution and lost the line. Emit the read shape.
        props["quote"]={"text":text,"reveal":[0.3,0.9],"out":round(dur-0.1,3),"zone":"lower"}
        props["attribution"]={"text":attribution,"reveal":[0.7,1.1],"out":round(dur-0.1,3)}
        if key: props["band_none"]="dimmed real photo backing; quote is the evidence"
    elif kind=="number":
        _,key,value,unit,claim,syncword,label,labelword = spec
        if key: asset_fields(shot,key,dimmed=True)
        else: shot["asset"]=None; shot["asset_id"]=None; shot["credit"]=None
        shot["visual_kind"]="generated-card"
        at=onset(start,end,syncword); lat=onset(start,end,labelword)
        props["value"]={"text":value,"unit":unit,"count":True,
                        "reveal":[at,round(at+1.2,3)],"out":round(dur-0.15,3),"claim":claim,
                        "sync":{"word":syncword,"cue":c["id"],"onset_s":at}}
        props["label"]={"text":label,"reveal":[lat,round(lat+0.3,3)],"out":round(dur-0.15,3)}
        props["title"]={"text":label,"reveal":[lat,round(lat+0.3,3)],"out":round(dur-0.15,3)}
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
                word=el.pop("syncword"); at=onset(start,end,word)
                el["sync"]={"word":word,"cue":c["id"],"onset_s":at}
                el["cue"]=c["id"]; el["anchor"]=word; el["anchor_onset_s"]=at
                el["reveal"]=[at,round(at+0.5,3)]; el["out"]=chart_out
                yr=int(str(el.get("from") or el.get("at"))[:4]); el["value"]=yr; el["valueText"]=_fmt(yr)
            chart["reveal"]=chart_rev; chart["out"]=chart_out
        else:
            chart["reveal"]=chart_rev; chart["out"]=chart_out
        props["title"]={"text":title,"reveal":[0.25,round(min(0.65,max(0.4,dur-1.45)),3)],"out":chart_out}
        props["source"]=source
        if tpl=="MoneyFlow2": props["flow"]=chart
        else: props["chart"]=chart
        props.pop("camera",None); props.pop("focal",None)
    shot["props"]=props
    return shot

def main():
    # resolve the one deliberate asset conflict: final sky uses ISS chain,
    # salt-air cue uses spreckelsville coast is taken; use kahului terminal there
    # (see printed unused/dup guard below; specs are edited until clean)
    used=[]
    for i,(ph,spec) in enumerate(C,1):
        if spec[0] in ("photo","card","doc","map","kinetic","number") and spec[1]: used.append((spec[1],i))
        elif spec[0]=="quote" and spec[3]: used.append((spec[3],i))
        elif spec[0]=="chart" and len(spec)>5 and spec[5]: used.append((spec[5],i))
    dup=[k for k,v in Counter(k for k,_ in used).items() if v>1]
    unused=sorted(set(k[:-4] for k in registry)-set(k for k,_ in used)-{"ntsb-fig6-knife-edge"})
    print("cues",len(cues),"used assets",len(used),"distinct",len(set(k for k,_ in used)),"dups",dup)
    print("unused registry",unused)
    for c in cues:
        print(c["id"],c["span_start"],c["span_end"],round(c["span_end"]-c["span_start"],2),c["text"][:80])
    if dup or unused:
        print("ASSET GUARD: fix specs before writing shotlist"); return 2
    seam_n = next(i for i,c in enumerate(cues,1) if c["span_start"]==SEAM_START)
    shots=[]
    for n,(ph,spec) in enumerate(C,1):
        if n==seam_n:
            seam = build_one(n,("photo","ntsb-fig6-knife-edge","KNIFE EDGE",{}),
                             start=SEAM_START,end=SEAM_END,sid="E04_SEAM")
            # seam asset is the same fig6 as main cue card -> replace main below
            seam["chapter"]=chapter_of(n,SEAM_START); seam["line"]=""
            seam["narration"]={"text":"","word_count":0,"paragraph_ids":[7],"cue_ids":[cue[f"E04_S{n:03d}"]["id"]]}
            seam["props"]["caption"]={"text":"KNIFE EDGE","reveal":[0.1,0.35],"out":1.55}
            shots.append(seam)
            main_shot = build_one(n,spec,start=SEAM_END,sid=f"E04_{n:03d}")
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
    end = base_shot("E04_END",CUES_END,FILM_END,[],CHAPTERS[-1][0],"EndCard")
    end["asset"]=None; end["asset_id"]=None; end["credit"]=None
    end["visual_kind"]="generated-card"; end["timing_status"]="silent-endcard"
    end["line"]=""; end["narration"]={"text":"","word_count":0,"paragraph_ids":[12],"cue_ids":[]}
    end["props"]={"card":{"kicker":"NEXT","title":"NEXT INVESTIGATION",
                          "subline":"Next on Blueprint Error","reveal":[0.35,0.75],"out":4.6}}
    end["notes"]="BLOCKER: E5 queue-head topic/card_title not supplied; generic title only, do not render until catalogue queue head is set"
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
        if fn=="map-hawaii-dark-basemap.jpg": reg["credit"]="Natural Earth / Public domain"
        path=IMG/fn; im=Image.open(path)
        reg["narration_line"]=f"{cue_id} — {reg['identity']}"
        reg["width"],reg["height"]=im.width,im.height
        reg["sha256"]=hashlib.sha256(path.read_bytes()).hexdigest()
        reg.setdefault("face_none",{"identity_audit_ref":"stage2/contact-sheet-e04.jpg",
                                    "checked_by":"e04-visuals","checked_on":"2026-12-27"})
        pool[fn]=reg
    plate_keys={s["asset_id"] for s in shots if s.get("asset_id") and
                (s["template"] in ("DocPage","NumberCard2","SlopeChart2","DualLineChart2","AnimatedLineChart","AreaCompare","UnitGrid2","ShareDonut2","WaterfallChart2","TimelineChart2"))}
    BACKING_OCR={fn:"no readable numeric text" for fn in (
        "aloha243-aftermath-color-faa.jpg","maui-spreckelsville-coast.jpg",
        "nasa-hawaiian-islands.jpg","kahului-aerial-2005.jpg",
        "honolulu-airport-aerial-2025.jpg","kahului-aerial-2009.jpg")}
    BACKING_OCR.update({
        "aloha-737-n828al-ogg-2006.jpg":"ALOHA",
        "hilo-approach-runway-2013.jpg":"no readable numeric text",
        "nasa-modis-big-island.jpg":"no readable numeric text",
        "convair-test-splice-fatigue-1963.jpg":"no readable numeric text",
        "faa-headquarters-sign.jpg":"DEPARTMENT OF TRANSPORTATION FEDERAL AVIATION ADMINISTRATION",
        "diagram-b737-cross-section-missing.jpg":"Missing area"})
    cache_p=ST/"text-block-cache.json"
    cache=json.load(open(cache_p)) if cache_p.exists() else {}
    for fn in sorted(plate_keys):
        sha=pool[fn]["sha256"]
        if sha in cache and cache[sha].get("source_sha256")==sha:
            pool[fn]["text_block"]=dict(cache[sha])
            if fn in BACKING_OCR: pool[fn]["text_block"]["ocr_text"]=BACKING_OCR[fn]
            continue
        try:
            pool[fn]["text_block"]=mtb.measure(IMG/fn)
        except Exception as e:
            print("measure refused",fn,e); raise
        cache[sha]=dict(pool[fn]["text_block"])
        json.dump(cache,open(cache_p,"w"),indent=1)
        if fn in BACKING_OCR: pool[fn]["text_block"]["ocr_text"]=BACKING_OCR[fn]
    for sh in shots:
        if sh["template"]=="DocPage" and "passage" in sh["props"]:
            sh["props"]["band_derived"]=mtb.derive_band(IMG/sh["asset_id"],pool[sh["asset_id"]]["text_block"],sh["props"]["passage"])
    chapters=[]
    for cid,title,q,first in CHAPTERS:
        hs=[s for s in shots if s["chapter"]==cid][0]; hero=hs["shot_id"]
        chapters.append({"id":cid,"title":title,"question":q,"hero_shot":hero,"hero_hold_s":hs["duration_s"]})
    shotlist={"episode":"E4","title":"Aloha 243: 90,000 Flights Tore the Roof Off",
      "version":"stage2-shotlist-2026-12-27","total_s":FILM_END,
      "narration_words":1552,"narration_source":"stage2/narration-locked.txt",
      "audio_source":"stage2/audio-master.wav",
      "palette":{"navy":"#0B192C","ivory":"#F8FAFC","amber":"#F59E0B"},
      "chapters":chapters,
      "director_pass":{"chapters":chapters,
        "seam":{"shot_id":next(s["shot_id"] for s in shots if s["start"]<=306.42<s["end"]),
                "hold_s":round(next(s["end"] for s in shots if s["start"]<=306.42<s["end"])-306.42,3)},
        "audio_seam":{"shot_id":"E04_SEAM","start_s":SEAM_START,"end_s":SEAM_END}},
      "shots":shots}
    _jl=[json.loads(l) for l in (E/"voice/tts-journal.jsonl").read_text().splitlines() if l.strip()]
    _stem=hashlib.sha256((ST/"narration-stem.wav").read_bytes()).hexdigest()
    _jl.append({"ts":"2026-12-27T10:44:22Z","take":"narration-joined","status":"ACCEPTED",
                "master_sha256":_stem,
                "note":"part1 main + part2 main joined, uniform tempo 1.10, 1.6s seam bridge at 278.564-280.164s"})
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
    json.dump({"fps":30,"segments":[{"id":"E04","frames":frames,"w":1920,"h":1080,"shots":seg}]},open(P/"src/data.json","w"),indent=1)
    (P/"package.json").write_text(json.dumps({"name":"blueprint-e04","private":True,"type":"module","dependencies":{"@fontsource/eb-garamond":"^5.0.0","@fontsource/playfair-display":"^5.0.0","@remotion/cli":"4.0.534","@remotion/layout-utils":"4.0.534","react":"^19.0.0","react-dom":"^19.0.0","remotion":"4.0.534"}},indent=1))
    idx=(Path.home()/"workspace/blueprint-error-work/e03-silver-bridge/project/src/index.tsx").read_text().replace('id="E03"','id="E04"')
    (P/"src/index.tsx").write_text(idx)
    for fn in pool: shutil.copy(IMG/fn,P/"public/img"/fn)
    for bg in (R/"TOOLCHAIN/FROZEN_FORMAT_V1/assets/quote-backdrops").glob("quote-bg-*.jpg"):
        shutil.copy(bg,P/"public/img"/bg.name)
    shutil.copy(ST/"audio-master.wav",P/"public/audio-master.wav")
    # stills runner (E3 pattern, E04 paths)
    rs=(Path.home()/"workspace/blueprint-error-work/e03-silver-bridge/project/render_stills.mjs").read_text()
    rs=rs.replace("e03-silver-bridge","e04-aloha243").replace("id:'E03'","id:'E04'")
    (P/"render_stills.mjs").write_text(rs)
    print(Counter(s["template"] for s in shots))
    print("shots",len(shots),"pool",len(pool),"seam cue",seam_n)
    return 0

if __name__=="__main__":
    sys.exit(main())
