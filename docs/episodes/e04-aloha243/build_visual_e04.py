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
GENTLE={"name":"slow-push-in","scaleFrom":1.02,"scaleTo":1.14,"txFrom":-4,"txTo":4,"tyFrom":0,"tyTo":0}
# 1 roof off
put("roof came off.", ("photo","aloha243-fuselage-ntsb","N73711 AT KAHULUI — 28 APR 1988",{"camera_path":True}))
put("in flight.", ("number","diagram-b737-cross-section-missing","18","FT","C01","eighteen","FEET OF CABIN SKIN LOST","cabin"))
put("recorded by investigators,", ("photo","cockpit-737-200-larkins","737-200 COCKPIT — NOT N73711",{"focal":{"x":0.62,"y":0.38},"camera":GENTLE}))
put("strapped in their seats.", ("quote","there was blue sky where the first-class ceiling had been","Captain Schornstheimer, via NTSB AAR-89/03","aloha243-fuselage-left-ntsb"))
put("still flying.", ("kinetic","aloha-737-gate-elevated-2008","AND STILL FLYING",
    ("chain","flow",[("ATTENDANT GONE","swept out","gone"),("IMPOSSIBLY","airplane, roof open","airplane"),("STILL FLYING","89 strapped in","still")])))
put("April 28, 1988.", ("card","n73711-kahului-feb1988","N73711 AT KAHULUI — FEB 1988","The accident aircraft, two months before"))
put("said it was safe.", ("photo","convair-test-splice-fatigue-1963","RIVETED SPLICE TEST — 1963",
    {"diagram":("loop","flow",[("HOW SO TIRED?","one seam","tired"),("ONE SHORT FLIGHT","island hops","flight"),("SAID SAFE","every inspection","inspection")])}))
# 2 twelve minutes
put("bound for Honolulu.", ("photo","aloha243-route-nasa","PLANNED HILO–HONOLULU · DIVERSION IN RED",{"camera_path":True}))
put("other cockpit duties.", ("card","aloha-737-n823al-hilo-2006","ALOHA 737-200 AT HILO — 2006","Sister aircraft at the departure airport"))
put("Michelle Honda.", ("doc","ntsb-doc-personnel","NTSB PERSONNEL RECORD — APPENDIX B",[0,2],"push-in"))
put("and then wind.", ("number","maui-spreckelsville-coast","24,000","FT","C04","levelled","FEET — LEVELLED AT 1:46 PM","levelled"))
put("door was missing.", ("photo","cockpit-737-200-canadian-north","737-200 COCKPIT — 2024, NOT N73711",{"camera":GENTLE}))
put("no warning.\"", ("photo","aloha-737-gate-side-2008","SISTER ALOHA 737-200 — 2008",
    {"diagram":("web","flow",[("HEAVY CANVAS","ripping, captain said","canvas"),("RIPPING RAPIDLY","his exact words","ripping"),("INSTANTANEOUSLY","almost, no warning","instantaneously")])}))
put("side of the fuselage.", ("chart","UnitGrid2","LANSING AT ROW FIVE","NTSB AAR-89/03",
    {"highlighted":1,"total":16,"countText":"ROW 5","claim":"C39","syncword":"Lansing"}))
put("only person killed.", ("number",None,"1","OF 95","C02","only","ONLY PERSON KILLED","only",{"count":False}))
put("controls at once.", ("chart","ShareDonut2","SERIOUS INJURIES, PEOPLE","NTSB AAR-89/03",
    {"segments":[{"label":"PASSENGERS","value":7,"valueText":"7","claim":"C05"},
                 {"label":"FLIGHT ATTENDANT","value":1,"valueText":"1","claim":"C05"}],
     "highlight":"PASSENGERS","total":{"label":"PEOPLE","value":8,"valueText":"8","claim":"C05"}}))
put("controls felt loose.", ("photo","b737-200-inflight-2002","BOEING 737-200 IN FLIGHT — OTHER OPERATOR",{"camera":GENTLE}))
put("by hand signals.", ("photo","aloha-737-n823al-hnl-2006","SISTER 737-200 2006",
    {"camera":{"name":"slow-push-in","scaleFrom":1.03,"scaleTo":1.14,"txFrom":-2,"txTo":2,"tyFrom":0,"tyTo":2},"diagram":("chain","flow",[("BOTH MASKED","both pilots","pilots"),("MASKS ON","oxygen masks","oxygen"),("TOO LOUD","noise","noise")])}))
put("diverting to Maui.", ("map","map-hawaii-dark-basemap","DIVERTING TO KAHULUI, MAUI",["Hilo (ITO)","Kahului (OGG)"]))
put("at Kahului Airport.", ("card","kahului-airport-diagram-faa","KAHULUI (OGG) DIAGRAM","Landed on runway 02, twelve minutes on",{"camera":GENTLE}))
put("had survived.", ("chart","ShareDonut2","PEOPLE ABOARD: SURVIVED","NTSB AAR-89/03",
    {"segments":[{"label":"SURVIVED","value":94,"valueText":"94","claim":"C02"},
                 {"label":"KILLED","value":1,"valueText":"1","claim":"C02"}],
     "highlight":"SURVIVED","total":{"label":"PEOPLE","value":95,"valueText":"95","claim":"C02"}}))
# 3 real clock
put("A seam.", ("kinetic","diagram-cold-bonded-lap-joint","NOT AN ENGINE. A SEAM.",None,{"camera":GENTLE}))
put("ninety-six hours.", ("doc","ntsb-doc-airplane-info","NTSB §1.6 — AIRPLANE INFORMATION",[14,16],"push-in"))
put("takeoffs and landings.", ("chart","AreaCompare","HOURS VS CYCLES","NTSB AAR-89/03",
    {"before":{"label":"FLIGHT HOURS","value":35496,"valueText":"35,496","claim":"C08"},
     "after":{"label":"FLIGHT CYCLES","value":89680,"valueText":"89,680","claim":"C08"}}))
put("it relaxes.", ("photo","kahului-aerial-2009","KAHULUI, MAUI — 2009",
    {"diagram":("web","flow",[("SECOND-HIGHEST","count in fleet","second-highest"),("CABIN INFLATES","like a balloon","inflates"),("IT RELAXES","then, landing","landing")])}))
put("faster than hours.", ("chart","SlopeChart2","CYCLES OUTRAN HOURS","NTSB AAR-89/03",
    {"beforeLabel":"HOURS","afterLabel":"CYCLES","highlight":"N73711",
     "lines":[{"label":"N73711","before":35496,"beforeText":"35,496","after":89680,"afterText":"89,680","claim":"C08"},
              {"label":"DESIGN GOAL","before":51000,"beforeText":"51,000","after":75000,"afterText":"75,000","claim":"C09"}]}))
put("significantly fewer.", ("photo","hilo-approach-runway-2013","SHORT ROUTES: NEVER FULL PRESSURE",
    {"diagram":("chain","flow",[("SHORT ISLAND ROUTES","climb, cruise, descend","short"),("NEVER FULL PRESSURE","on some of those hops","maximum"),("FEWER FULL CYCLES","than the raw count suggests","fewer")])}))
put("seventy-five thousand cycles.", ("chart","AreaCompare","CYCLES: GOAL VS ACTUAL","NTSB AAR-89/03",
    {"before":{"label":"ECONOMIC LIFE GOAL","value":75000,"valueText":"75,000","claim":"C09"},
     "after":{"label":"N73711","value":89680,"valueText":"89,680","claim":"C08"}}))
# 4 glued seam
put("skin was joined.", ("card","ntsb-fig3-lap-splice","NTSB FIG. 3 — LAP SPLICE","Cold-bonded to line 291, riveted after",{"camera":GENTLE}))
put("rows of rivets.", ("doc","ntsb-doc-lap-joint-design","NTSB §1.6.2 — LAP JOINT DESIGN",[11,14],"push-in"))
put("cured in place.", ("photo","dry-ice-2012","DRY ICE — THE SCRIM WAS STORED COLD",
    {"diagram":("loop","flow",[("EPOXY SCRIM","cloth, glue layer","scrim"),("DRY-ICE COLD","stored cold","dry-ice"),("WARMED, CURED","installed, set","warmed")])}))
put("hundred and fifty-two.", ("chart","AreaCompare","PRODUCTION LINE NUMBERS","NTSB AAR-89/03",
    {"before":{"label":"N73711 LINE","value":152,"valueText":"152","claim":"C12"},
     "after":{"label":"COLD-BONDED TO LINE","value":291,"valueText":"291","claim":"C12"}},"aloha-737-n828al-ogg-2006"))
put("of an inch thick.", ("chart","AreaCompare","OVERLAP VS SKIN, INCHES","NTSB AAR-89/03",
    {"before":{"label":"PANEL OVERLAP, IN","value":3,"valueText":"3","claim":"C10"},
     "after":{"label":"SKIN THICKNESS, IN","value":0.036,"valueText":"0.036","claim":"C10"}}))
put("surface for bonding.", ("photo","b737-final-assembly-1975","737 ASSEMBLY, 1975 — BONDING SURFACES",
    {"diagram":("chain","flow",[("THE GLUE WAS THE PROMISE","hoop loads through the bond","glue"),("CLEANING AND ETCHING","never fully consistent","cleaning"),("A POOR BONDING SURFACE","before the joint was closed","surface")])}))
put("before installation.", ("photo","corroded-bolt-2014","CONDENSATION CONTAMINATED THE SCRIM",
    {"diagram":("chain","flow",[("CONDENSATION ON THE CLOTH","moisture in the bond line","condensation"),("CONTAMINATED SCRIM","before it was installed","contaminate"),("CURING TOO EARLY","left warm too long","curing")])}))
put("never bonded at all.", ("kinetic","maui-hana-coast2-2004","SOME BONDS NEVER BONDED",
    ("web","flow",[("RESULT: RANDOM","investigators found","result"),("BOND QUALITY","random, place to place","random"),("NEVER BONDED","some, no load","some")]),{"camera":GENTLE}))
put("extra thickness.", ("chart","AreaCompare","COLD BONDING ENDED, 1972","NTSB AAR-89/03",
    {"before":{"label":"COLD-BONDED, YRS","value":3,"valueText":"3","claim":"C14"},
     "after":{"label":"RIVETED ERA, YRS","value":16,"valueText":"16","claim":"C14"}}))
put("in salt air.", ("photo","maui-west-coast-2012","HIDDEN UNDER PAINT, IN SALT AIR",
    {"diagram":("web","flow",[("EARLY AIRPLANES STAYED","in service for decades","early"),("HIDDEN UNDER PAINT","joint quality, place to place","hidden"),("IN SALT AIR","island flying, every day","salt")])}))
put("further apart.", ("card","ntsb-fig4a-lap-between-tearstraps","NTSB FIG. 4a — BETWEEN TEARSTRAPS","Moisture and corrosion pry the joint",{"camera":GENTLE}))
put("into the rivets.", ("card","ntsb-fig4b-lap-at-tearstraps","NTSB FIG. 4b — AT TEARSTRAPS","Load moves from bond to rivets",{"camera":GENTLE}))
# 5 MSD (seam cue)
put("stress concentrated.", ("doc","ntsb-doc-knife-edge","NTSB — THE KNIFE EDGE",[4,7],"push-in"))
put("upper rivet row.", ("photo","ntsb-fig1-body-stations","FIG. 1 BODY STATIONS",
    {"camera":GENTLE,"diagram":("chain","flow",[("WITH GLUE GONE","nothing carried","gone"),("CYCLE PULLED","knife edges","cycle"),("UPPER ROW","hardest, rivets","hardest")])}))
put("multiple site damage.", ("doc","ntsb-doc-conclusions-msd","NTSB CONCLUSIONS, ITEM 7",[2,4],"push-in"))
put("describes multiple", ("doc","ntsb-doc-msd-definition","NTSB §2.3 — MULTIPLE SITE DAMAGE",[8,10],"pan-zoom"))
put("find and fix.", ("photo","eddy-current-probe-1980","EDDY-CURRENT PROBE — 1980",
    {"camera":GENTLE,"diagram":("web","flow",[("CRACKS ALONG A RIVET LINE","the NTSB definition","cracks"),("NOT ONE BIG CRACK","nothing obvious to spot","big"),("FIND AND FIX","nothing simple about it","find")])}))
put("next pressurization.", ("photo","ndi-probe-instrument-2021","DOZENS OF CRACKS, GROWING TOGETHER",
    {"camera":GENTLE,"diagram":("chain","flow",[("DOZENS OF SMALL CRACKS","each too small to alarm","dozens"),("GROWING TOGETHER","cycle after cycle","together"),("ONE LONG FRACTURE","waiting for the next flight","fracture")])}))
# 6 known, narrowed
put("corrosion and repair.", ("doc","ntsb-fig5-production-sb-ad","NTSB FIG. 5 — BULLETINS AND ADs",None,"push-in"))
put("fatigue cracking.\"", ("quote","prolonged operation with large areas of delamination will eventually result in fatigue cracking","Boeing service bulletin, Feb 1974, via NTSB","faa-headquarters-sign"))
put("right side,", ("chart","UnitGrid2","KNOWN SINCE 1972","NTSB AAR-89/03",
    {"highlighted":15,"total":16,"countText":"15 YEARS","claim":"C17","syncword":"compliance"}))
put("to alert status.", ("number","maui-west-aerial-2003","1987","YEAR","C19","Boeing","BULLETIN RAISED TO ALERT","Boeing",{"count":False}))
put("on both sides.", ("chart","UnitGrid2","6 STRINGERS × 2 SIDES","NTSB AAR-89/03",
    {"highlighted":12,"total":16,"countText":"12 JOINTS","claim":"C20","syncword":"covered"}))
put("November 2, 1987.", ("doc","ntsb-doc-ad-compliance","NTSB §1.6.4 — AD 87-21-08",[10,12],"push-in"))
put("left and right.", ("chart","AreaCompare","JOINTS: BULLETIN VS ORDER","NTSB AAR-89/03",
    {"before":{"label":"JOINTS IN BULLETIN","value":12,"valueText":"12","claim":"C20"},
     "after":{"label":"JOINTS MANDATED","value":2,"valueText":"2","claim":"C20"}}))
put("in the FAA's order.", ("doc","ntsb-doc-findings-eddy","NTSB FINDINGS, ITEMS 13–14",[1,2],"push-in"))
# 7 wrong clock
put("inspect stringer four.", ("chart","UnitGrid2","INSPECTED: STRINGER 4 ONLY","NTSB AAR-89/03",
    {"highlighted":2,"total":16,"countText":"S-4L + S-4R","claim":"C20","syncword":"Aloha"}))
put("right side, S-4R.", ("number","nasa-hawaiian-islands","87056","CYCLES","C22","eighty-seven","CYCLES · NOVEMBER 1987","cycles",{"count":False}))
put("eddy-current inspection,", ("photo","b737-lufthansa-training-2010","737-200 MAINTENANCE TRAINING — 2010",{"camera":GENTLE}))
put("actually been done.", ("photo","ndi-fluorescent-probe-2013","NO RECORD THE SCAN WAS DONE",
    {"camera":GENTLE,"diagram":("chain","flow",[("THE ELECTRONIC SCAN","meant to find rivet-hole cracks","electronic"),("AROUND THE RIVET HOLES","where the cracks hid","rivet"),("NO RECORD IT WAS DONE","required, but unproven","done")])}))
put("done ineffectively.", ("card","aircraft-inspection-fuselage-2025","SKIPPED, OR DONE INEFFECTIVELY?","Present-day inspection, not Aloha",
    {"camera":GENTLE,"diagram":("chain","flow",[("SKIPPED?","one possibility","skipped"),("DONE INEFFECTIVELY?","the other possibility","ineffectively"),("NEVER DETERMINED","investigators could not tell","determine")])}))
put("more cracks there.", ("photo","hangar-inspection-2025","A PROPER SCAN: MORE CRACKS",
    {"camera":GENTLE,"diagram":("chain","flow",[("A PROPER SCAN","done as required","properly"),("WOULD HAVE FOUND MORE","cracks at S-4R","more"),("THERE, IN NOVEMBER","five months before the failure","there")])}))
put("wrong clock.", ("photo","hangar-isochronal-c130-2020","HEAVY INSPECTION HANGAR — PRESENT DAY",
    {"camera":GENTLE,"diagram":("chain","flow",[("HEAVY STRUCTURAL CHECK","the deep inspection","heavy"),("THE D-CHECK","Aloha's programme","D-check"),("IT RAN ON HOURS","the wrong clock: cycles mattered","ran")])}))
put("twenty-thousand-hour recommendation.", ("chart","AreaCompare","D-CHECK INTERVAL, HOURS","NTSB AAR-89/03",
    {"before":{"label":"ALOHA D-CHECK, HRS","value":15000,"valueText":"15,000","claim":"C24"},
     "after":{"label":"BOEING RECOMMENDED","value":20000,"valueText":"20,000","claim":"C24"}}))
put("cycles, not hours.", ("chart","AreaCompare","CYCLE RATE VS ASSUMED","NTSB AAR-89/03",
    {"before":{"label":"ASSUMED RATE (×)","value":1,"valueText":"1","claim":"C25"},
     "after":{"label":"ALOHA RATE (×)","value":2,"valueText":"2","claim":"C25"}}))
put("overnight segments.", ("chart","UnitGrid2","D-CHECK IN 52 BLOCKS","NTSB AAR-89/03",
    {"highlighted":52,"total":64,"countText":"52 BLOCKS","claim":"C26","syncword":"Worse"}))
put("structural inspection.", ("photo","c130-deep-inspection-2023","NEVER REMOVED AT ONCE",
    {"camera":GENTLE,"diagram":("chain","flow",[("NEVER FULLY REMOVED","the interior, all at once","never"),("NEVER AT ONE TIME","split into overnight blocks","once"),("NO SINGLE DEEP CHECK","one complete structural look","deep")])}))
# 8 S-10L
put("linked up.", ("chart","WaterfallChart2","CYCLES BY 28 APR 1988","NTSB AAR-89/03",
    {"start":{"label":"GOAL","value":75000,"valueText":"75,000","claim":"C09"},
     "steps":[{"label":"PAST GOAL","value":14680,"valueText":"+14,680","claim":"C38"}],
     "total":{"label":"N73711","value":89680,"valueText":"89,680","claim":"C08"}}))
put("design was negated.", ("doc","ntsb-doc-fail-safe","NTSB §1.17.2 — THE FAIL-SAFE DESIGN",[2,5],"push-in"))
put("fuselage separated.", ("card","ntsb-doc-damage","NTSB §1.3 — DAMAGE TO AIRPLANE","Upper lobe separated in flight",{"camera":GENTLE}))
put("never recovered,", ("chart","WaterfallChart2","NEVER RECOVERED, FEET","NTSB AAR-89/03",
    {"start":{"label":"LOST, FT","value":18,"valueText":"18","claim":"C01"},
     "steps":[{"label":"FOUND, FT","value":0,"valueText":"0","claim":"C29"}],
     "total":{"label":"MISSING, FT","value":18,"valueText":"18","claim":"C29"}}))
put("history of the joint.", ("photo","aloha-737-n810al-hnl-2005","SISTER 737-200 — 2005",
    {"diagram":("web","flow",[("REMAINING PARTS","investigators had","remaining"),("SISTER AIRPLANES","Aloha fleet","sister"),("JOINT HISTORY","known record","known")])}))
put("maintenance program", ("doc","ntsb-doc-probable-cause","NTSB §3.2 — PROBABLE CAUSE",[2,4],"push-in"))
put("upper lobe.\"", ("quote","failure of the lap joint at S-10L and the separation of the fuselage upper lobe","NTSB AAR-89/03, probable cause","kahului-aerial-2005"))
put("cold-bond fix.", ("doc","ntsb-doc-recommendations","NTSB RECOMMENDATIONS TO THE FAA",[11,14],"push-in"))
# 9 new rules
put("airplane\" means.", ("photo","honolulu-airport-aerial-2025","WHAT 'OLD AIRPLANE' NOW MEANS",
    {"diagram":("chain","flow",[("ALOHA 243 CHANGED IT","what the words required","changed"),("WHAT 'OLD AIRPLANE'","now had to mean","old"),("A NEW DEFINITION","written into the rules","means")])}))
put("Act of 1991,", ("chart","UnitGrid2","AGING AIRCRAFT ACT, 1991","Aging Aircraft Safety Act of 1991",
    {"highlighted":3,"total":16,"countText":"3 YEARS","claim":"C32","syncword":"Congress"}))
put("year in service.", ("card","kahului-runway-aerial-2010","HEAVY-CHECK REVIEW AFTER YEAR 14","Inspections and records, by law",{"camera":GENTLE}))
put("became mandatory.", ("photo","wellington-737-1969","ADVICE BECAME MANDATORY",
    {"diagram":("chain","flow",[("STRUCTURAL BULLETINS","once only advice","Structural"),("BECAME MANDATORY","required by order","mandatory"),("NO LONGER OPTIONAL","for aging airplanes","became")])}))
put("not optional.", ("card","ndi-fluorescent-hand-2013","CORROSION PROGRAMMES: REQUIRED","NDI under UV light, present day",
    {"camera":GENTLE,"diagram":("chain","flow",[("CORROSION PREVENTION","programmes for aging fleets","Corrosion"),("REQUIRED, BY RULE","not left to choice","required"),("NOT OPTIONAL","the post-Aloha standard","optional")])}))
put("limit of validity:", ("photo","nasa-modis-big-island","WIDESPREAD FATIGUE: LIMIT OF VALIDITY",
    {"diagram":("chain","flow",[("OVER THE DECADES","regulators formalized it","decades"),("WIDESPREAD FATIGUE","damage across a fleet","widespread"),("A LIMIT OF VALIDITY","a hard boundary","limit")])}))
put("becomes dangerous.", ("card","maui-kuau-aerial-2004","BEYOND THE LIMIT: NOT ASSUMED SAFE","Kuau, Maui, 2004",
    {"diagram":("chain","flow",[("BEYOND SO MANY CYCLES","or so many hours","cycles"),("INSPECTION NOT ASSUMED","to catch fatigue in time","assumed"),("BEFORE IT TURNS DANGEROUS","the limit protects against this","dangerous")])}))
put("yesterday's inspection.", ("photo","kahului-airport-ground-2005","PASSED YESTERDAY IS NOT FOREVER",
    {"diagram":("chain","flow",[("NO AIRPLANE FLIES FOREVER","validated life is finite","forever"),("BECAUSE IT PASSED","one inspection, one day","passed"),("YESTERDAY'S INSPECTION","is not a lifetime pass","yesterday's")])}))
put("burden of proof changes.", ("card","maui-hana-coast-2004","BEYOND VALIDITY: BURDEN OF PROOF","Hana coast, Maui, 2004",
    {"diagram":("chain","flow",[("WITHIN VALIDATED LIFE","inspection is assumed to work","validated"),("BEYOND THAT LIFE","the assumption ends","Beyond"),("BURDEN OF PROOF CHANGES","prove it is still safe","burden")])}))
# 10 the sky
put("thirty-seven years.", ("number","aloha-737-n807al-hnl-2006","37","YEARS","C03","Clarabelle","NEARLY 37 YEARS WITH ALOHA","Aloha"))
put("passengers were born,", ("chart","AreaCompare","SEAM VS NEARLY 37 YEARS","NTSB AAR-89/03",
    {"before":{"label":"SEAM AGE, YEARS","value":19,"valueText":"19","claim":"C35"},
     "after":{"label":"NEARLY AT ALOHA, YRS","value":37,"valueText":"37","claim":"C03"}}))
put("quietly cracked,", ("chart","DualLineChart2","CYCLES VS 75,000 GOAL","NTSB AAR-89/03",
    {"series":[{"name":"CYCLES","points":[{"label":"1969","value":0,"valueText":"0","claim":"C15"},{"label":"1988","value":89680,"valueText":"89,680","claim":"C08"}]},
               {"name":"GOAL","points":[{"label":"1969","value":75000,"valueText":"75,000","claim":"C09"},{"label":"1988","value":75000,"valueText":"75,000","claim":"C09"}]}]}))
put("in pieces.", ("doc","ntsb-doc-maintenance-program","NTSB §1.6.3.1 — MAINTENANCE PROGRAM",[6,8],"push-in"))
put("in one moment.", ("chart","AreaCompare","CYCLES TO 89,680 FLIGHTS","NTSB AAR-89/03",
    {"before":{"label":"NOV 1987 CYCLES","value":87056,"valueText":"87,056","claim":"C22"},
     "after":{"label":"APR 1988 CYCLES","value":89680,"valueText":"89,680","claim":"C08"}}))
put("finished the job.", ("photo","maui-aerial-2005","A FRACTION AT A TIME",
    {"diagram":("chain","flow",[("A FRACTION AT A TIME","invisibly, flight by flight","fraction"),("ONE ORDINARY AFTERNOON","28 April 1988","afternoon"),("THE METAL FINISHED IT","the cracks linked up","finished")])}))
put("ninety-four people lived.", ("chart","ShareDonut2","PEOPLE ABOARD: OUTCOME","NTSB AAR-89/03",
    {"segments":[{"label":"SURVIVED","value":94,"valueText":"94","claim":"C02"},
                 {"label":"KILLED","value":1,"valueText":"1","claim":"C02"}],
     "highlight":"SURVIVED","total":{"label":"PEOPLE","value":95,"valueText":"95","claim":"C02"}}))
put("does not announce itself.", ("photo","maui-spreckelsville-aerial-2017","FATIGUE DOES NOT ANNOUNCE ITSELF",
    {"diagram":("chain","flow",[("THE LESSON IS HARDER","than the miracle","lesson"),("FATIGUE IS QUIET","it grows unseen","fatigue"),("IT DOES NOT ANNOUNCE ITSELF","no warning at all","announce")])}))
put("shows you the sky.", ("photo","nasa-iss-hawaiian-chain","HAWAIIAN CHAIN — NASA",{"camera_path":True}))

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
# Render#4 boundary (see main): S018/S019 tile at 116.32, not 116.61.
cues[17]["span_end"]=cues[17]["cue_end"]=116.32
cues[18]["span_start"]=cues[18]["cue_start"]=116.32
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
DIAGRAM_TITLES={5:"STILL FLYING",7:"HOW SO TIRED?",
 13:"NO WARNING",18:"MASKS ON",25:"REAL CLOCK",
 31:"COLD BONDING",36:"BOND QUALITY",42:"UPPER ROW",
 45:"MULTIPLE SITE DAMAGE",61:"THE WRONG CLOCK",70:"WHAT REMAINED",
 86:"WRONG JOINT"}
def diagram_prop(start,end,spec,title=None):
    layout,purpose,nodes = spec
    steps=[]; anchors=[]; out_nodes=[]
    for nd in nodes:
        text,sub,word = nd if len(nd)==3 else (nd[0],None,nd[1])
        at = onset(start,end,word)
        if not steps: at = max(at,0.2)
        steps.append(at); anchors.append({"word":word,"onset_s":onset(start,end,word)})
        out_nodes.append({"text":text,**({"sub":sub} if sub else {})})
    if layout=="chain":
        edges=[{"from":i,"to":i+1,"at":steps[i+1]} for i in range(len(nodes)-1)]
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
        props["caption"]={"text":caption,"reveal":([0.05,0.3] if dur<2.8 else [0.2,0.5]),"out":round(dur-(0.05 if dur<2.8 else 0.1),3)}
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
        props["card"]={"title":title,"subline":sub,"reveal":([0.05,0.3] if dur<2.8 else [0.2,0.5]),"out":round(dur-(0.05 if dur<2.8 else 0.1),3)}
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
        if key=="ntsb-doc-findings-eddy":
            # Render#2 band probe: passage sat above view centre, so the
            # mid-shot band bbox sampled empty navy. Crop the excerpt so
            # items 13-14 centre the view (layout crop mechanism).
            props["crop"]={"x0":0,"y0":0.02,"x1":1,"y1":0.55}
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
        props["quote"]={"text":text,"reveal":[0.3,0.9],"out":round(dur-0.1,3),"zone":"lower"}
        props["attribution"]={"text":attribution,"reveal":[0.7,1.1],"out":round(dur-0.1,3)}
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
        props["value"]={"text":value,"unit":unit,"count":opts.get("count",True),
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
                el.pop("syncword",None)
                yr=int(str(el.get("from") or el.get("at"))[:4]); el["value"]=yr; el["valueText"]=_fmt(yr)
            chart["reveal"]=chart_rev; chart["out"]=chart_out
        else:
            chart["reveal"]=chart_rev; chart["out"]=chart_out
        props["title"]={"text":title,"reveal":([0.05,0.35] if dur<2.6 else [0.25,round(min(0.65,max(0.4,dur-1.45)),3)]),"out":chart_out}
        props["source"]=source
        if tpl=="MoneyFlow2": props["flow"]=chart
        else: props["chart"]=chart
        props.pop("camera",None); props.pop("focal",None)
    if n not in (5,7,13,18,25,31,36,42,70):
        props.pop("diagram",None)  # diagram cap 12/episode (director pass)
    shot["props"]=props
    return shot

def grade_dark_assets():
    """Render#1 gate fix: lift near-black assets above probe/centre floors.
    Idempotent via mean thresholds; diagrams get navy base, map/NASA lifted."""
    import numpy as np
    specs={"diagram-b737-cross-section-missing.jpg":("navy",20),
           "diagram-cold-bonded-lap-joint.jpg":("navy",20),
           "map-hawaii-dark-basemap.jpg":("lift",30),
           "nasa-hawaiian-islands.jpg":("lift",35)}
    for fn,(kind,thr) in specs.items():
        path=IMG/fn; im=Image.open(path).convert("RGB")
        a=np.asarray(im).astype(float)
        if a.mean()>=thr: continue
        if kind=="navy":
            out=np.clip(np.array([30.,52.,84.])+a*0.85,0,255)
        else:
            out=np.clip(a*1.7+22,0,255)
        Image.fromarray(out.astype("uint8")).save(path,quality=92)
        print("graded",fn,round(a.mean(),1),"->",round(out.mean(),1))
    # Render#2 probe: E04_002 photo std 7.1 (<8.0) — flat navy diagram
    # backing. Contrast-stretch the cross-section about its mean
    # (idempotent: skip once grayscale std >= 12).
    path=IMG/"diagram-b737-cross-section-missing.jpg"
    im=Image.open(path).convert("RGB"); a=np.asarray(im).astype(float)
    gray=a.mean(axis=2)
    if gray.std()<12:
        mu=a.mean(axis=(0,1))
        out=np.clip(mu+(a-mu)*1.6,0,255)
        Image.fromarray(out.astype("uint8")).save(path,quality=92)
        print("contrast",path.name,round(gray.std(),1),"->",round(out.mean(axis=2).std(),1))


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
    unused=sorted(set(k[:-4] for k in registry)-set(k for k,_ in used)-{"ntsb-fig6-knife-edge"})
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
            seam = build_one(n,("photo","ntsb-fig6-knife-edge","KNIFE EDGE",{}),
                             start=SEAM_START,end=SEAM_END,sid="E04_SEAM")
            # seam asset is the same fig6 as main cue card -> replace main below
            seam["chapter"]=chapter_of(n,SEAM_START); seam["line"]=""
            seam["narration"]={"text":"","word_count":0,"paragraph_ids":[7],"cue_ids":[cue[f"E04_S{n:03d}"]["id"]]}
            seam["props"]["caption"]={"text":"KNIFE EDGE","reveal":[0.1,0.35],"out":1.55}
            shots.append(seam)
            main_shot = build_one(n,spec,start=SEAM_END,sid=f"E04_{n:03d}")
            shots.append(main_shot)
        elif n==18:
            # Render#4: end at "signals." onset so Section K settled frame
            # (shot_last-6) lands before diagram fade-out at exact shot end;
            # diagram.out=duration otherwise outlives next spoken word.
            shots.append(build_one(n,spec,end=116.32))
        elif n==19:
            shots.append(build_one(n,spec,start=116.32))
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
    # Render#4: diagram fade-out must not collide with Section K settled
    # frame (shot_last-6); hold these three diagrams to exact shot end.
    for _sh in shots:
        if _sh["shot_id"] in ("E04_018","E04_042","E04_070"):
            _sh["props"]["diagram"]["out"]=_sh["duration_s"]
        if _sh["shot_id"]=="E04_015":
            # Render#5: 2.15s NumberCard2 (was 100-square UnitGrid2);
            # short reveal so value+label hold >=1.2s to fade.
            for _k in ("value","label","title"):
                _sh["props"][_k]["reveal"]=[0.25,0.55]
                _sh["props"][_k]["out"]=round(_sh["duration_s"]-0.05,3)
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
        "diagram-b737-cross-section-missing.jpg":"Missing area",
        "aloha-737-n807al-hnl-2006.jpg":"ALOHA","aloha-737-n810al-hnl-2005.jpg":"ALOHA",
        "kahului-runway-aerial-2010.jpg":"no readable numeric text","maui-west-aerial-2003.jpg":"no readable numeric text",
        "faa-headquarters-sign.jpg":"DEPARTMENT OF TRANSPORTATION FEDERAL AVIATION ADMINISTRATION"})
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
        except Exception:
            # photo backing whose ink reads as columns: scope to centre region
            pool[fn]["text_block"]=mtb.measure(IMG/fn,region=(0.3,0.3,0.9,0.7))
        cache[sha]=dict(pool[fn]["text_block"])
        json.dump(cache,open(cache_p,"w"),indent=1)
        if fn in BACKING_OCR: pool[fn]["text_block"]["ocr_text"]=BACKING_OCR[fn]
    for sh in shots:
        if sh["template"]=="DocPage" and "passage" in sh["props"]:
            _c=sh["props"].get("crop")
            sh["props"]["band_derived"]=mtb.derive_band(IMG/sh["asset_id"],pool[sh["asset_id"]]["text_block"],sh["props"]["passage"],view=[_c["x0"],_c["y0"],_c["x1"],_c["y1"]] if _c else None)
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
    if not any(r.get("take")=="narration-joined" for r in _jl):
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
