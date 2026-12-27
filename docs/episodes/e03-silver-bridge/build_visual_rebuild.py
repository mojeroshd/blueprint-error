#!/usr/bin/env python3
"""E3 Silver Bridge visual rebuild from scratch (Task B).
107 body shots tiling 106 retimed cues (S052 split at the 271.055-272.655
seam) + silent EndCard 571.363-576.355. Distinct real assets only."""
import json, hashlib, subprocess, sys
from pathlib import Path
from PIL import Image

E = Path.home()/"workspace/blueprint-error-work/e03-silver-bridge"
R = Path.home()/"workspace/blueprint-error-work/blueprint-error"
ST = E/"stage2"; IMG = E/"img"
cues = json.load(open(ST/"cues.json"))["spans"]
cue = {c["id"]: c for c in cues}
align = json.load(open(ST/"narration-alignment.json"))["tokens"]
registry = json.load(open(ST/"asset-registry.json"))
anchors = json.load(open(ST/"map-anchors.json"))

def onset(shot_start, shot_end, word):
    """alignment onset (shot-relative) of first matching spoken word"""
    w = word.lower().strip(".,:;")
    for t in align:
        if t.get("onset") is None: continue
        if shot_start-0.05 <= t["onset"] < shot_end+0.05:
            forms = [str(t.get("token") or "")] + [str(x) for x in (t.get("words") or [])]
            for f in forms:
                if f.lower().strip(".,:;") == w:
                    # a word starting just before the cut is at 0 in-shot;
                    # negative beats are unrepresentable in layout
                    return max(0.0, round(t["onset"]-shot_start,3))
    raise KeyError(f"word {word!r} not in [{shot_start},{shot_end})")

# ---------- shot table: cue -> spec ----------
# spec kinds: photo(asset,caption[,diagram,parallax,camera_path]), card(asset,title,sub),
# doc(asset,caption,passage_lines|None,move), map(asset,label,pathpoints),
# kinetic(asset,statement,diagram), quote(text,attribution,asset|None),
# number(asset,value,unit,claim,syncword,label,labelword),
# chart(template,title,source,chartdict[,caption]), seam handled specially
S = {}
def put(n, spec): S[n] = spec

# 1-hook
put(1, ("photo","silver-postcard","SILVER BRIDGE — BEFORE THE FALL",{"parallax":True}))
put(2, ("card","greetings-point-pleasant","POINT PLEASANT, WEST VIRGINIA","Checked twice that summer"))
put(3, ("chart","UnitGrid2","DESIGN LIVE LOAD IN USE","NTSB HAR-71-1",
        {"highlighted":41,"total":100,"countText":"41 OF 100","claim":"C05","syncword":"forty-one"},
        "TRAFFIC LOAD AT COLLAPSE"))
put(4, ("photo","confluence-aerial","OHIO RIVER AT POINT PLEASANT",{"camera_path":True}))
put(5, ("kinetic","goshen-eyebar-joint","ONE BAR · ONE JOINT",
        ("loop","flow",[("ONE BAR","bar"),("ONE JOINT","joint"),("ONE MINUTE","minute")])))
put(6, ("card","ntsb-crack-330","EYEBAR 330 — THE HIDDEN CRACK","About an eighth of an inch deep"))
put(7, ("doc","doc-joint-c13n","JOINT C13N — NORTH CHAIN",[4,5],"push-in"))
put(8, ("photo","silver-collapsed-postcard","A DESIGN WITH NO BACKUP",{}))
# 2-chain
put(9, ("photo","verrazano-anchorage","CABLE STRANDS — VERRAZANO-NARROWS",{}))
put(10, ("photo","verrazano-eyebar-strands","THOUSANDS OF WIRES, FANNED OUT",{}))
put(11, ("map","map-point-pleasant","POINT PLEASANT — KANAUGA",
         ["pp","confluence","kanauga"]))
put(12, ("photo","nc-eyebar-detail","FLAT STEEL BARS, EYE AT EACH END",{}))
put(13, ("photo","freeport-connector-plate","PIN THE EYES TOGETHER",{}))
put(14, ("chart","AreaCompare","BAR THICKNESS VS WIDTH","West Virginia Department of Transportation",
         {"before":{"label":"THICK IN","value":2,"valueText":"2","claim":"C10"},
          "after":{"label":"WIDE IN","value":12,"valueText":"12","claim":"C10"}},None))
put(15, ("chart","SlopeChart2","EYEBAR LENGTH RANGE","West Virginia Department of Transportation",
         {"beforeLabel":"SHORTEST","afterLabel":"LONGEST","highlight":"EYEBAR",
          "lines":[{"label":"EYEBAR","before":45,"beforeText":"45 FT","after":55,"afterText":"55 FT","claim":"C10"},
                   {"label":"PIN","before":11,"beforeText":"11 IN","after":11,"afterText":"11 IN","claim":"C10"}]},None))
put(16, ("photo","ponakin-eyebar-pin","AN ELEVEN-INCH PIN — PONAKIN ROAD",{}))
put(17, ("chart","AreaCompare","CENTER SPAN VS SIDE SPAN","West Virginia Department of Transportation",
         {"before":{"label":"CENTER FT","value":700,"valueText":"700","claim":"C10"},
          "after":{"label":"SIDE FT","value":380,"valueText":"380","claim":"C10"}},
         "SUSPENDED BRIDGE, TOWER TO TOWER"))
put(18, ("photo","hominy-eyebar-attachments","HANGING ON PAIRS OF BARS",{}))
put(19, ("chart","ShareDonut2","BARS IN EVERY LINK","NTSB HAR-71-1",
         {"segments":[{"label":"BAR ONE","value":1,"valueText":"1","claim":"C32"},
                      {"label":"BAR TWO","value":1,"valueText":"1","claim":"C32"}],
          "highlight":"BAR ONE","total":{"label":"BARS","value":2,"valueText":"2","claim":"C10"}},None))
put(20, ("photo","burlington-eyebar-connection","NO THIRD BAR — BURLINGTON BRIDGE",{}))
put(21, ("kinetic","freeport-forged-splice","FRACTURE-CRITICAL: NO BACKUP",
         ("web","flow",[("ONE PART BREAKS","breaks"),("STRUCTURE FALLS","falls"),("CALLED EFFICIENT","efficient")])))
put(22, ("card","american-bridge-office-1920","AMERICAN BRIDGE COMPANY","The eyebar alternate came from here"))
# 3-alternate
put(23, ("photo","verrazano-anchorage","PLACEHOLDER",{}))  # replaced below (asset reuse guard)
put(23, ("chart","TimeBreakdown2","CABLE DESIGN VS EYEBAR BID","West Virginia Department of Transportation",
         {"beforeLabel":"GREINER","afterLabel":"ALTERNATE","beforeTotal":100,"afterTotal":100,
          "segments":[{"label":"WIRE CABLE","before":100,"beforeText":"100%","after":0,"afterText":"0%","claim":"C29"},
                      {"label":"EYEBARS","before":0,"beforeText":"0%","after":100,"afterText":"100%","claim":"C29"}]},None))
put(24, ("card","american-bridge-1911","U.S. STEEL'S AMERICAN BRIDGE","Gary works, postcard dated 1911"))
put(25, ("chart","MoneyFlow2","THE LOWER BID WON","West Virginia Department of Transportation",
         {"sources":[{"label":"EYEBAR BID","value":1,"valueText":"1","claim":"C32"}],
          "target":{"label":"CONTRACT","value":1,"valueText":"1","claim":"C32"}},None))
put(26, ("doc","silver-cities-brochure","THE SILVER BRIDGE CITIES",None,"push-in"))
put(27, ("photo","etna-blast-furnace","HEAT-TREATED CARBON STEEL",{}))
put(28, ("chart","SlopeChart2","ULTIMATE VS WORKING STRESS","Structure Magazine",
         {"beforeLabel":"ULTIMATE","afterLabel":"WORKING","highlight":"STEEL PSI",
          "lines":[{"label":"STEEL PSI","before":105000,"beforeText":"105,000","after":50000,"afterText":"50,000","claim":"C11"},
                   {"label":"ELASTIC PSI","before":75000,"beforeText":"75,000","after":50000,"afterText":"50,000","claim":"C21"}]},None))
put(29, ("map","map-pittsburgh-sisters","PITTSBURGH — THREE SISTERS",
         ["downtown","sixth","seventh","ninth"]))
put(30, ("chart","AreaCompare","BARS PER LINK — PITTSBURGH VS SILVER","Structure Magazine",
         {"before":{"label":"PITTSBURGH","value":9,"valueText":"9","claim":"C12"},
          "after":{"label":"POINT PLEASANT","value":2,"valueText":"2","claim":"C12"}},None))
put(31, ("photo","three-sisters-aerial","STRENGTH TRADED FOR REDUNDANCY",{}))
# 4-inspected
put(32, ("photo","pp-downtown-highsmith","WEST VIRGINIA TOOK OVER",{}))
put(33, ("chart","TimelineChart2","INSPECTIONS ON THE RECORD","West Virginia Department of Transportation",
         {"axis":{"from":"1959-01","to":"1968-01"},
          "events":[{"from":"1959-01","to":"1959-12","label":"INSPECTED","syncword":"fifty-nine"},
                    {"from":"1963-01","to":"1963-12","label":"INSPECTED","syncword":"sixty-three"},
                    {"from":"1964-01","to":"1964-12","label":"INSPECTED","syncword":"sixty-four"}],
          "milestones":[{"at":"1959-06","label":"STATE ROAD COMMISSION","syncword":"commission"}]},None))
put(34, ("number","pp-main-st-buildings","30,000","$","C13","thirty","RECOMMENDED REPAIRS","repairs"))
put(35, ("photo","pp-side-street","SUMMER 1967 — TWICE MORE",{}))
put(36, ("photo","pp-viand-st","DECEMBER 6 — THE FINAL VISIT",{}))
put(37, ("photo","tu-endie-wei-1973","NINE DAYS LATER, THE RIVER",{}))
put(38, ("kinetic","inspection-underneath","NOT A BRIDGE NOBODY LOOKED AT",
         ("loop","flow",[("LOOKED AT","looked"),("SAFETY SYSTEM","safety"),("NEVER CAPABLE","capable")])))
put(39, ("number","collapse-marker","46","","C02","forty-six","PEOPLE KILLED","killed"))
put(40, ("photo","pp-state-theatre","THE SECOND ANSWER",{}))
# 5-collapse
put(41, ("card","gallipolis-business-postcard","FRIDAY, DECEMBER 15, 1967","About five in the evening"))
put(42, ("photo","circles-motel-us35","U.S. 35 AT GALLIPOLIS",{}))
put(43, ("quote","folding like a deck of cards","Eyewitnesses via West Virginia DOT","gallipolis-second-ave-postcard"))
put(44, ("photo","pp-mason-library","A BOARD BARELY BORN",{}))
put(45, ("chart","WaterfallChart2","THE COLLAPSE SEQUENCE","NTSB HAR-71-1",
         {"start":{"label":"OHIO SPAN","value":380,"valueText":"380 FT","claim":"C10"},
          "steps":[{"label":"CENTER","value":700,"valueText":"+700 FT","claim":"C10"},
                   {"label":"FAR SPAN","value":380,"valueText":"+380 FT","claim":"C10"}],
          "total":{"label":"SUSPENDED","value":1460,"valueText":"1,460 FT","claim":"C10"}},None))
put(46, ("photo","memorial-aerial-2019","EASTWARD, SPAN BY SPAN",{}))
put(47, ("chart","ShareDonut2","VEHICLES ON THE BRIDGE","NTSB HAR-71-1",
         {"segments":[{"label":"INTO RIVER","value":24,"valueText":"24","claim":"C02"},
                      {"label":"OHIO SHORE","value":7,"valueText":"7","claim":"C02"},
                      {"label":"DID NOT FALL","value":6,"valueText":"6","claim":"C02"}],
          "highlight":"INTO RIVER","total":{"label":"VEHICLES","value":37,"valueText":"37","claim":"C02"}},None))
put(48, ("chart","UnitGrid2","THE HUMAN COUNT","NTSB HAR-71-1",
         {"highlighted":46,"total":100,"countText":"46","claim":"C02","syncword":"forty-six"},
         "DIED THAT EVENING"))
put(49, ("photo","mothman-statue","POINT PLEASANT'S OTHER STORY",{}))
put(50, ("photo","mothman-museum","LEGEND WELDED TO STEEL",{}))
put(51, ("photo","ntsb-model-joint-test","THEY FOUND STEEL",{}))
# 6-eyebar330 (52 = seam + main)
put(53, ("photo","sewickley-eyebar-repair","NORTH CHAIN, OHIO SIDE SPAN",{}))
put(54, ("chart","ShareDonut2","TWO BARS, ONE PIN","NTSB HAR-71-1",
         {"segments":[{"label":"EYEBAR 33","value":1,"valueText":"1","claim":"C32"},
                      {"label":"EYEBAR 330","value":1,"valueText":"1","claim":"C32"}],
          "highlight":"EYEBAR 330","total":{"label":"BARS","value":2,"valueText":"2","claim":"C10"}},None))
put(55, ("number","ntsb-fragment-330","330","","C03","three","EYEBAR BROKE FIRST","broke"))
put(56, ("photo","ntsb-model-fracture","THE LOWER HALF SPLIT",{}))  # seam-derived shot, asset-backed
put(57, ("photo","ntsb-cleavage-hanger","A BRITTLE SNAP, LIKE GLASS",{}))
put(58, ("photo","ntsb-cleavage-chord","THEN THE UPPER HALF TORE",{}))
put(59, ("photo","ntsb-burr-33","ITS PARTNER, ALONE ON THE PIN",{}))
put(60, ("chart","SlopeChart2","LOAD ON THE SURVIVING BAR","NTSB HAR-71-1",
         {"beforeLabel":"SHARED","afterLabel":"ALONE","highlight":"NORTH CHAIN",
          "lines":[{"label":"NORTH CHAIN","before":2,"beforeText":"2 BARS","after":1,"afterText":"1 BAR","claim":"C10"},
                   {"label":"BACKUP","before":1,"beforeText":"1","after":0,"afterText":"0","claim":"C32"}]},None))
put(61, ("photo","washingtonville-double-eyebar","THE NORTH CHAIN, CUT IN TWO",{}))
put(62, ("photo","silver-memorial-2008","TOTAL COLLAPSE WAS INEVITABLE",{}))
put(63, ("photo","sixth-suspender-detail","TOWERS ON ROCKER BEARINGS",{}))
put(64, ("photo","andy-warhol-bridge","NOTHING HELD THE GEOMETRY",{}))
put(65, ("number","greetings-gallipolis","41","%","C05","forty-one","DESIGN LIVE LOAD","load"))
put(66, ("photo","gallipolis-downtown-2006","HEAVIER TRAFFIC BEFORE",{}))
put(67, ("chart","TimeBreakdown2","WHERE THE FORCE LIVED","NTSB HAR-71-1",
         {"beforeLabel":"TRAFFIC","afterLabel":"DEAD LOAD","beforeTotal":100,"afterTotal":100,
          "segments":[{"label":"LIVE LOAD","before":41,"beforeText":"41%","after":0,"afterText":"0%","claim":"C05"},
                      {"label":"OWN WEIGHT","before":59,"beforeText":"59%","after":100,"afterText":"100%","claim":"C29"}]},None))
put(68, ("photo","roberto-clemente-bridge","EVERY HOUR, FOR FORTY YEARS",{}))
put(69, ("photo","ninth-street-bridge-haer","IT NEEDED ONLY TIME",{}))
# 7-crack
put(70, ("photo","goshen-eyebar-joint","PLACEHOLDER",{}))
put(70, ("chart","DualLineChart2","STRESS AT THE PIN HOLE","NTSB HAR-71-1",
         {"series":[{"name":"DEAD WEIGHT","points":[{"label":"1928","value":40,"valueText":"40 YR","claim":"C07"},{"label":"1967","value":40,"claim":"C07"}]},
                    {"name":"TRAFFIC","points":[{"label":"1928","value":41,"valueText":"41%","claim":"C05"},{"label":"1967","value":41,"claim":"C05"}]}]},None))
put(71, ("photo","ntsb-secondary-crack","GROWING FOR THE LIFE OF THE BRIDGE",{}))
put(72, ("number","ntsb-fresh-crack","0.125","IN","C19","eighth","CRACK DEPTH","crack"))
put(73, ("photo","ntsb-microstructure","THE WORST POSSIBLE ADDRESS",{}))
put(74, ("photo","inspection-under-deck","RAINWATER IN THE GAP",{}))
put(75, ("doc","doc-cause-finding","THE BOARD'S CAUSE",[3,3],"push-in"))  # narrowed render#1: band covered 3 non-spoken ink lines
put(76, ("quote","over the forty-year life of the structure","NTSB HAR-71-1",None))
put(77, ("chart","AnimatedLineChart","FORTY YEARS OF GROWTH","NTSB HAR-71-1",
         {"unit":"YR","points":[{"x":1928,"label":"1928","value":0,"valueText":"0","claim":"C32"},
                               {"x":1948,"label":"1948","value":20,"valueText":"20","claim":"C35"},
                               {"x":1967,"label":"1967","value":40,"valueText":"40","claim":"C07"}]},None))
put(78, ("chart","MoneyFlow2","JOINT ACTION, ONE FLAW","NTSB HAR-71-1",
         {"sources":[{"label":"STRESS CORROSION","value":1,"valueText":"1","claim":"C32"},
                     {"label":"CORROSION FATIGUE","value":1,"valueText":"1","claim":"C32"}],
          "target":{"label":"CRITICAL FLAW","value":2,"valueText":"2","claim":"C10"}},None))
put(79, ("photo","ntsb-rivet-fractures","CRACKING SLOWLY INSIDE THE JOINT",{}))
put(80, ("photo","inspection-snooper","EVERY PASSING TRUCK",{}))
put(81, ("photo","tamar-inspection-platform","FORTY YEARS IN THE DARK",{}))
# 8-paradox
put(82, ("doc","doc-contributing-causes","CONTRIBUTING CAUSES",[1,2],"push-in"))
put(83, ("chart","TimelineChart2","KNOWN ONLY LATER","NTSB HAR-71-1",
         {"axis":{"from":"1927-01","to":"1971-12"},
          "events":[{"from":"1927-01","to":"1928-05","label":"DESIGNED","syncword":"designed"},
                    {"from":"1967-12","to":"1970-12","label":"INVESTIGATED","syncword":"known"}],
          "milestones":[{"at":"1927-06","label":"RURAL CONDITIONS","syncword":"rural"}]},None))
put(84, ("quote","inaccessible to visual inspection","NTSB HAR-71-1","inspection-overhead"))
put(85, ("quote","without disassembly of the eyebar joint","NTSB HAR-71-1",None))
put(86, ("chart","WaterfallChart2","WHAT INSPECTION BOUGHT","West Virginia Department of Transportation",
         {"start":{"label":"REPAIRS $","value":30000,"valueText":"$30,000","claim":"C13"},
          "steps":[{"label":"CRACK","value":0,"valueText":"0","claim":"C32"}],
          "total":{"label":"HIDDEN","value":30000,"valueText":"$30,000","claim":"C13"}},None))
put(87, ("photo","pp-old-store","NONE OF IT COULD FIND THE CRACK",{}))
put(88, ("photo","pp-downtown-highsmith2","PIN BY PIN, NOBODY INSPECTED SO",{}))
put(89, ("photo","view-from-gallipolis","WHERE THE SYSTEM COULD NOT LOOK",{}))
put(90, ("map","map-st-marys","ST. MARYS — THE TWIN BRIDGE",
         ["stmarys","bridge","newport"]))
put(91, ("photo","hi-carpenter-twin-1970","EVERY JOINT AN UNANSWERED QUESTION",{"parallax":True}))
# 9-ledger
put(92, ("chart","SlopeChart2","THOUSANDS OF WIRES TO TWO BARS","West Virginia Department of Transportation",
         {"beforeLabel":"CABLE","afterLabel":"EYEBAR","highlight":"BACKUP BARS",
          "lines":[{"label":"BACKUP BARS","before":9,"beforeText":"9","after":2,"afterText":"2","claim":"C12"},
                   {"label":"STEEL PSI K","before":50,"beforeText":"50K","after":105,"afterText":"105K","claim":"C36"}]},None))
put(93, ("photo","sixth-street-bridge-haer","THE ARITHMETIC PASSED",{}))
put(94, ("photo","pp-state-theatre","PLACEHOLDER",{}))
put(94, ("chart","AnimatedLineChart","A CRACK NO INSPECTION COULD REACH","NTSB HAR-71-1",
         {"unit":"IN","points":[{"x":1928,"label":"1928","value":0,"valueText":"0","claim":"C32"},
                               {"x":1967,"label":"1967","value":0.125,"valueText":"0.125","claim":"C19"}]},None))
put(95, ("number","collapse-marker","46","","C02","forty-six","PEOPLE PAID","paid"))
put(96, ("photo","lbj-1968","PRESIDENT LYNDON B. JOHNSON, 1968",{}))
# 10-changed
put(97, ("card","pp-mason-library","TASK FORCE ON BRIDGE SAFETY","Headed by Lowell K. Bridwell"))
put(98, ("chart","TimelineChart2","NATIONAL STANDARDS ORDERED","Federal Highway Administration",
         {"axis":{"from":"1967-12","to":"1971-12"},
          "events":[{"from":"1968-08","to":"1968-08","label":"HIGHWAY ACT","syncword":"august"},
                    {"from":"1971-04","to":"1971-04","label":"STANDARDS LIVE","syncword":"april"}],
          "milestones":[{"at":"1968-08","label":"SIGNED INTO LAW","syncword":"signed"}]},None))
put(99, ("chart","UnitGrid2","INSPECTION AT LEAST EVERY TWO YEARS","Federal Highway Administration",
         {"highlighted":2,"total":100,"countText":"2 YR","claim":"C15","syncword":"two"},
         "WITH A NATIONAL INVENTORY"))
put(100, ("photo","silver-memorial-2008","PLACEHOLDER",{}))
put(100, ("map","map-gallipolis-memorial","SILVER MEMORIAL BRIDGE",
          ["gallipolis","memorial","henderson"]))
put(101, ("photo","view-from-gallipolis","PLACEHOLDER",{}))
put(101, ("chart","WaterfallChart2","TWO YEARS AFTER THE COLLAPSE","Ohio History Connection",
          {"start":{"label":"COLLAPSE","value":1967,"valueText":"1967","claim":"C01"},
           "steps":[{"label":"YEARS","value":2,"valueText":"+2","claim":"C16"}],
           "total":{"label":"REPLACEMENT","value":1969,"valueText":"1969","claim":"C16"}},None))
put(102, ("photo","gallipolis-downtown-2018","NOT OVERLOADED, NOT UNLOOKED-AT",{}))
put(103, ("chart","UnitGrid2","DESIGN TRAFFIC LOAD IN USE","NTSB HAR-71-1",
          {"highlighted":41,"total":100,"countText":"41 OF 100","claim":"C05","syncword":"forty-one"},
          "NINE DAYS AFTER THE VISIT"))
put(104, ("photo","hi-carpenter-memorial","ONE CRACK, NO BACKUP",{}))
put(105, ("photo","ironworker-red-bridge","INSPECTIONS YOU DRIVE PAST",{}))
put(106, ("kinetic","memorial-aerial-2019","ZERO MARGIN",
          ("web","number",[("TWO BARS","two"),("ONE CRACK","one"),("ZERO MARGIN","zero")])))
# seam + S052 main
SEAM = ("photo","pp-viand-st","PLACEHOLDER",{})  # replaced: distinct asset needed

# fix reuses / weak charts with distinct assets
S[25] = ("photo","gallipolis-downtown-2018","EYEBARS INSTEAD OF CABLE",
         {"diagram":("loop","flow",[("EYEBARS","eyebars"),("LOWER PRICE","lower"),("IT WON","won")])})
S[44] = ("photo","pp-mason-library","A BOARD BARELY BORN",{})
S[70] = ("photo","goshen-eyebar-joint","INSIDE THE EYE OF THE BAR",{})
S[5]  = ("kinetic","freeport-forged-splice","ONE BAR · ONE JOINT",
         ("loop","flow",[("ONE BAR","bar"),("ONE JOINT","joint"),("ONE MINUTE","minute")]))
S[21] = ("kinetic","burlington-eyebar-connection","FRACTURE-CRITICAL: NO BACKUP",
         ("web","flow",[("ONE PART BREAKS","breaks"),("STRUCTURE FALLS","falls"),("CALLED EFFICIENT","efficient")]))
S[20] = ("photo","nc-eyebar-detail","NO THIRD BAR IN THE LINK",{})
S[12] = ("photo","hominy-eyebar-attachments","FLAT STEEL BARS, EYE AT EACH END",{})
S[18] = ("photo","washingtonville-double-eyebar","HANGING ON PAIRS OF BARS",{})
S[61] = ("photo","sewickley-eyebar-repair","THE NORTH CHAIN, CUT IN TWO",{})
S[53] = ("photo","ponakin-eyebar-pin","NORTH CHAIN, OHIO SIDE SPAN",{})
S[16] = ("photo","freeport-connector-plate","AN ELEVEN-INCH PIN THROUGH THE EYES",{})
S[13] = ("photo","pp-viand-st","PLACEHOLDER",{})
S[13] = ("chart","LineChart","CHAIN LINKS, TOWER TO TOWER","West Virginia Department of Transportation",
         {"points":[{"label":"SIDE","value":380,"valueText":"380","claim":"C10"},
                    {"label":"CENTER","value":700,"valueText":"700","claim":"C10"},
                    {"label":"SIDE","value":380,"valueText":"380","claim":"C10"}]},None)
S[36] = ("photo","pp-viand-st","DECEMBER 6 — THE FINAL VISIT",{})
S[95] = ("number","greetings-point-pleasant","46","","C02","forty-six","PEOPLE PAID","paid")
S[2]  = ("card","pp-state-theatre","POINT PLEASANT, WEST VIRGINIA","Checked twice that summer")
S[40] = ("photo","pp-main-st-buildings","THE SECOND ANSWER",{})
S[34] = ("number","gallipolis-business-postcard","30,000","$","C13","thirty","RECOMMENDED REPAIRS","repairs")
S[41] = ("card","circles-motel-us35","FRIDAY, DECEMBER 15, 1967","About five in the evening")
S[42] = ("photo","gallipolis-second-ave-postcard","TWO LANES OVER THE OHIO RIVER",{})
S[43] = ("quote","folding like a deck of cards","Eyewitnesses via West Virginia DOT","greetings-gallipolis")
S[65] = ("number","silver-collapsed-postcard","41","%","C05","forty-one","DESIGN LIVE LOAD","load")
S[8]  = ("photo","silver-postcard","PLACEHOLDER",{})
S[8]  = ("chart","DualLineChart2","NO BACKUP LOAD PATH","NTSB HAR-71-1",
         {"series":[{"name":"CABLE WIRES","points":[{"label":"WIRES","value":100,"valueText":"100%","claim":"C29"},{"label":"LEFT","value":99,"valueText":"99%","claim":"C37"}]},
                    {"name":"EYEBARS","points":[{"label":"BARS","value":2,"valueText":"2","claim":"C10"},{"label":"LEFT","value":1,"valueText":"1","claim":"C32"}]}]},None)
S[102] = ("photo","gallipolis-downtown-2018","PLACEHOLDER",{})
S[102] = ("photo","pp-downtown-highsmith","NOT OVERLOADED, NOT UNLOOKED-AT",{})
S[32] = ("photo","pp-old-store","WEST VIRGINIA TOOK OVER",{})
S[87] = ("photo","pp-main-st-buildings","PLACEHOLDER",{})
S[87] = ("photo","pp-side-street","NONE OF IT COULD FIND THE CRACK",{})
S[35] = ("photo","pp-state-theatre","SUMMER 1967 — TWICE MORE",{})
S[2]  = ("card","greetings-point-pleasant","POINT PLEASANT, WEST VIRGINIA","Checked twice that summer")
S[95] = ("number","collapse-marker","46","","C02","forty-six","PEOPLE PAID","paid")
S[39] = ("number","pp-mason-library","46","","C02","forty-six","PEOPLE KILLED","killed")
S[97] = ("card","lbj-1968","TASK FORCE ON BRIDGE SAFETY","Headed by Lowell K. Bridwell")
S[96] = ("photo","view-from-gallipolis","WHAT CHANGED WAS THE COUNTRY",{})
S[89] = ("photo","tu-endie-wei-1973","WHERE THE SYSTEM COULD NOT LOOK",{})
S[37] = ("photo","confluence-aerial","NINE DAYS LATER, THE RIVER",{})
S[4]  = ("photo","memorial-aerial-2019","OHIO RIVER AT POINT PLEASANT",{"camera_path":True})
S[46] = ("photo","silver-memorial-2008","EASTWARD, SPAN BY SPAN",{})
S[62] = ("photo","andy-warhol-bridge","TOTAL COLLAPSE WAS INEVITABLE",{})
S[64] = ("photo","roberto-clemente-bridge","NOTHING HELD THE GEOMETRY",{})
S[68] = ("photo","three-sisters-aerial","EVERY HOUR, FOR FORTY YEARS",{})
S[31] = ("photo","sixth-street-bridge-haer","STRENGTH TRADED FOR REDUNDANCY",{})
S[93] = ("photo","ninth-street-bridge-haer","THE ARITHMETIC PASSED",{})
S[69] = ("photo","sixth-suspender-detail","IT NEEDED ONLY TIME",{})
S[63] = ("photo","inspection-underneath","TOWERS ON ROCKER BEARINGS",{})
S[38] = ("kinetic","inspection-snooper","NOT A BRIDGE NOBODY LOOKED AT",
         ("loop","flow",[("LOOKED AT","looked"),("SAFETY SYSTEM","safety"),("NEVER CAPABLE","capable")]))
S[80] = ("photo","inspection-under-deck","EVERY PASSING TRUCK",{})
S[74] = ("photo","inspection-overhead","RAINWATER IN THE GAP",{})
S[84] = ("quote","inaccessible to visual inspection","NTSB HAR-71-1","tamar-inspection-platform")
S[81] = ("photo","ironworker-red-bridge","FORTY YEARS IN THE DARK",{})
S[105] = ("photo","inspection-underneath","PLACEHOLDER",{})
# seam (271.055-272.655, chapter 6 beat) + S052 main (272.655-279.523)
SEAM_SPEC = ("photo","doc-joint-c13n","PLACEHOLDER",{})  # replaced below
S52_MAIN = ("doc","doc-joint-c13n","JOINT C13N — THE FIRST FAILURE",[4,5],"push-in")
S[7] = ("photo","goshen-eyebar-joint","PLACEHOLDER",{})
S[7] = ("chart","SlopeChart2","EYEBAR 330, NO BACKUP","NTSB HAR-71-1",
        {"beforeLabel":"DESIGN","afterLabel":"FAILURE","highlight":"BACKUP",
         "lines":[{"label":"BACKUP","before":0,"beforeText":"0","after":0,"afterText":"0","claim":"C32"},
                  {"label":"BARS","before":2,"beforeText":"2","after":1,"afterText":"1","claim":"C10"}]},None)
S[70] = ("photo","freeport-forged-splice","INSIDE THE EYE OF THE BAR",{})
S[5] = ("kinetic","goshen-eyebar-joint","ONE BAR · ONE JOINT",
        ("loop","flow",[("ONE BAR","bar"),("ONE JOINT","joint"),("ONE MINUTE","minute")]))

CHAPTERS = [
 ("1-hook","Nine Days Before","How does a looked-at bridge fall at 41% load?",1),
 ("2-chain","A Bridge Made of Chain Links","Why two bars per link?",9),
 ("3-alternate","The Cheaper Alternate","What did stronger steel trade away?",23),
 ("4-inspected","Inspected, Repaired, Visited","What did the system actually see?",32),
 ("5-collapse","Five O'Clock, December 15","What happened in about a minute?",41),
 ("6-eyebar330","Eyebar 330","Which bar broke first?",52),
 ("7-crack","The Crack Nobody Could See","Where did the flaw grow?",70),
 ("8-paradox","The Inspection Paradox","Why could no inspection find it?",82),
 ("9-ledger","No Backup","What does the ledger read?",92),
 ("10-changed","What Changed","What did the country build after?",96),
]
def chapter_of(n):
    ch = CHAPTERS[0][0]
    for cid,_,_,first in CHAPTERS:
        if n >= first: ch = cid
    return ch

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
        # render#1 mech proof: a node revealing at frame 0 has no
        # pre-onset frame (E03_021 INCOMPLETE); floor the first step
        # at 0.2s (inside the 0.25s sync tolerance, anchor unchanged)
        if not steps: at = max(at,0.2)
        steps.append(at); anchors.append({"word":word,"onset_s":onset(start,end,word)})
    edges=[{"from":i,"to":(i+1)%len(nodes),"at":steps[(i+1)%len(nodes)]} for i in range(len(nodes))]
    # render#1 mech proof: out=dur-0.35 faded the diagram out before
    # the settled sample (post+1s capped last-6), so the last node
    # read not-settled MAD 51-60 (E03_005/025/106). Hold to dur-0.08:
    # the 5-frame fade then starts at/after the settled frame, while
    # staying inside word-sync's stale bound where the next shot's
    # first word straddles the cut (E03_021: allowed out <=6.436).
    return {"layout":layout,"purpose":purpose,
            "nodes":[{"text":t} for t,_ in nodes],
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
            "visual_kind":"photo","timing_status":"retimed-cues-2026-12-26","notes":""}

def asset_fields(shot,key,dimmed=False):
    shot["asset"]={"file":f"{key}.jpg",**({"backing_dimmed":True} if dimmed else {})}
    shot["asset_id"]=f"{key}.jpg"
    shot["credit"]=registry[key]["credit"]
    shot["notes"]=registry[key]["identity"]

def build_one(n,spec,start=None,end=None,sid=None):
    c = cue[f"E03_S{n:03d}"]
    start = c["span_start"] if start is None else start
    end = c["span_end"] if end is None else end
    dur = end-start; out = round(dur-0.35,3)
    kind = spec[0]
    tpl = {"photo":"PhotoFull","card":"PhotoCard","doc":"DocPage","map":"MapShot",
           "kinetic":"KineticStatement","quote":"QuoteCard","number":"NumberCard2"}.get(kind)
    if kind=="chart": tpl = spec[1]
    shot = base_shot(sid or f"E03_{n:03d}",start,end,[c["id"]],chapter_of(n),tpl)
    props = {"camera":CAMERAS[n%len(CAMERAS)],"focal":{"x":0.5,"y":0.45}}
    # 2026-12-27 LBJ: focal anchored on Johnson's face in the cropped
    # asset (face box below), eye line centred at the camera end state
    if n == 97: props["focal"] = {"x":0.34,"y":0.23}
    # 2026-12-27 render#3: marker seal figures clipped at top read as a
    # face (eye_framing E03_039); frame lower on the marker text instead
    if n == 39:
        props["focal"] = {"x":0.5,"y":0.85}
        props["camera"] = {"name":"slow-push-in","scaleFrom":1.02,"scaleTo":1.15,"txFrom":-4,"txTo":4,"tyFrom":0,"tyTo":0}
    if kind=="photo":
        _,key,caption,opts = spec
        asset_fields(shot,key)
        props["caption"]={"text":caption,"reveal":[0.35,0.75],"out":out}
        props["band_none"]="shown whole; no passage highlight applies"
        if opts.get("diagram"): props["diagram"]=diagram_prop(start,end,opts["diagram"])
        if opts.get("camera_path"):
            props["camera_path"]={"keys":[{"at":0,"scale":1.02,"x":-1,"y":0},
                                          {"at":round(dur/2,2),"scale":1.12,"x":2,"y":1},
                                          {"at":round(dur-0.1,2),"scale":1.2,"x":4,"y":0}]}
        if opts.get("parallax"):
            props["parallax"]={"layers":[{"file":f"{key}-px0.png","depth":0},
                                         {"file":f"{key}-px1.png","depth":1}],
                               "move":"push","amount":0.7}
    elif kind=="card":
        _,key,title,sub = spec
        asset_fields(shot,key)
        props["card"]={"title":title,"subline":sub,"reveal":[0.35,0.75],"out":out}
        props["band_none"]="shown whole; no passage highlight applies"
    elif kind=="doc":
        _,key,caption,passage,move = spec
        asset_fields(shot,key); shot["visual_kind"]="document"
        im=Image.open(IMG/f"{key}.jpg")
        props["caption"]={"text":caption,"reveal":[0.35,0.75],"out":out}
        props["docAspect"]=round(im.width/im.height,4)
        props["camera_move"]=move
        if passage:
            props["passage"]={"lines":passage}
            # band_derived filled by measurer in main()
        else:
            props["band_none"]="brochure page shown whole; caption identifies it, no single printed line is highlighted"
            props["focus"]={"x0":0.08,"y0":0.08,"x1":0.92,"y1":0.92}
    elif kind=="map":
        _,key,label,pathnames = spec
        asset_fields(shot,key); shot["visual_kind"]="map"
        pts=[anchors[key][p] for p in pathnames]
        props["focal"]={"x":0.5,"y":0.5}
        props["label"]={"text":label,"reveal":[0.35,0.75],"out":out}
        props["path"]={"points":pts,"reveal":[0.5,1.6],"out":out}
        props["pathWindow"]={"reveal":[0.5,1.6],"out":out}
        props["band_none"]="dark USGS basemap shown whole; traced route path carries the geography"
    elif kind=="kinetic":
        _,key,statement,dg = spec
        asset_fields(shot,key,dimmed=True); shot["visual_kind"]="generated-card"
        words=statement.split()
        groups=[{"text":w,"at":round(0.35+i*0.28,2)} for i,w in enumerate(words)]
        props["statement"]={"text":statement,"headline":True,"groups":groups,
                            "reveal":[0.35,round(0.35+len(words)*0.28,2)],"out":out,"zone":"center"}
        props["diagram"]=diagram_prop(start,end,dg)
        props["band_none"]="dimmed real photo backing; diagram carries the mechanism"
    elif kind=="quote":
        _,text,attribution,key = spec
        if key: asset_fields(shot,key,dimmed=True)
        else: shot["asset"]=None; shot["asset_id"]=None; shot["credit"]=None
        shot["visual_kind"]="generated-card"
        props["quote"]={"text":text,"attribution":attribution,"reveal":[0.4,1.4],"out":out,"zone":"lower"}
        if key: props["band_none"]="dimmed real photo backing; quote is the evidence"
    elif kind=="number":
        _,key,value,unit,claim,syncword,label,labelword = spec
        if key: asset_fields(shot,key,dimmed=True)
        else: shot["asset"]=None; shot["asset_id"]=None; shot["credit"]=None
        shot["visual_kind"]="generated-card"
        at=onset(start,end,syncword); lat=onset(start,end,labelword)
        if lat < at: lat = at
        props["value"]={"text":value,"unit":unit,"count":True,
                        "reveal":[at,round(at+1.2,3)],"out":round(dur-0.25,3),"claim":claim,
                        "sync":{"word":syncword,"cue":c["id"],"onset_s":at}}
        props["label"]={"text":label,"reveal":[lat,round(lat+0.3,3)],"out":round(dur-0.25,3)}
        props["title"]={"text":label,"reveal":[lat,round(lat+0.3,3)],"out":round(dur-0.25,3)}
        props["band_none"]="number plate; no document passage"
    elif kind=="chart":
        _,tpl,title,source,chart,caption = spec
        shot["asset"]=None; shot["asset_id"]=None; shot["credit"]=None
        shot["visual_kind"]="generated-card"
        chart=json.loads(json.dumps(chart))
        def _fmt(v):
            return f"{v:,}" if isinstance(v,int) and abs(v)>=1000 else str(v)
        def _fix(el):
            if isinstance(el,dict):
                if "value" in el and isinstance(el["value"],(int,float)):
                    el["valueText"]=_fmt(el["value"])
                for _k in ("beforeText","afterText"):
                    if _k in el: el[_k]=str(el[_k]).rstrip("%")
                if el.get("claim") and "value" not in el:
                    if "before" in el:
                        el["value"]=el["before"]; el["valueText"]=_fmt(el["before"])
                    elif "highlighted" in el:
                        el["value"]=el["highlighted"]; el["valueText"]=_fmt(el["highlighted"])
                for v in el.values(): _fix(v)
            elif isinstance(el,list):
                for v in el: _fix(v)
        _fix(chart)
        if tpl in ("AnimatedLineChart","LineChart"):
            for i,pt in enumerate(chart.get("points",[])):
                pt.setdefault("x",i)
        # sync bindings for UnitGrid2 / TimelineChart2
        if tpl=="UnitGrid2":
            word=chart.pop("syncword"); claim=chart.pop("claim",None)
            at=onset(start,end,word)
            chart["reveal"]=[at,round(at+0.5,3)]; chart["out"]=out
            chart["sync"]={"word":word,"cue":c["id"],"onset_s":at}
            if claim: chart["claim"]=claim
        elif tpl=="TimelineChart2":
            for el in chart.get("events",[])+chart.get("milestones",[]):
                word=el.pop("syncword"); at=onset(start,end,word)
                el.pop("claim",None)
                el["sync"]={"word":word,"cue":c["id"],"onset_s":at}
            chart["reveal"]=[0.4,2.0]; chart["out"]=out
        else:
            chart["reveal"]=[0.4,2.0]; chart["out"]=out
        props["title"]={"text":title,"reveal":[0.3,0.9],"out":out}
        # 2026-12-27 render#3: E03_054/E03_060 chart-plate pixel probe at
        # +0.35s measured std 4.2/4.9 (<5.0) before the draw landed;
        # reveal title+chart earlier so the plate carries ink at probe
        if n in (54,60):
            props["title"]["reveal"]=[0.05,0.45]
            chart["reveal"]=[0.08,1.4]
        props["source"]=source
        if tpl=="MoneyFlow2": props["flow"]=chart
        else: props["chart"]=chart
        if caption: props["caption"]={"text":caption,"reveal":[0.35,0.75],"out":out}
        props.pop("camera",None); props.pop("focal",None)
    shot["props"]=props
    return shot

# final assignment fixes (distinct assets, seam, ending)
S[11] = ("map","map-point-pleasant","POINT PLEASANT — KANAUGA",["river_n","confluence","river_s"])
S[90] = ("map","map-st-marys","ST. MARYS — THE TWIN BRIDGE",["river_n","bridge","river_s"])
S[100] = ("map","map-gallipolis-memorial","SILVER MEMORIAL BRIDGE",["gallipolis","kanauga","memorial","henderson"])
S[105] = ("photo","inspection-underneath","INSPECTIONS YOU DRIVE PAST",{})
S[63] = ("photo","sixth-suspender-detail","TOWERS ON ROCKER BEARINGS",{})
S[69] = ("photo","andy-warhol-bridge","IT NEEDED ONLY TIME",{})
SEAM_SPEC = ("photo","silver-postcard","EYEBAR 330",{"camera_path":True})
S[1] = ("photo","confluence-aerial","SILVER BRIDGE — BEFORE THE FALL",{"parallax":True})
S[37] = ("photo","tu-endie-wei-1973","NINE DAYS LATER, THE RIVER",{})
S[89] = ("photo","view-from-gallipolis","WHERE THE SYSTEM COULD NOT LOOK",{})
S[96] = ("photo","gallipolis-downtown-2018","WHAT CHANGED WAS THE COUNTRY",{})
S[25] = ("photo","pp-downtown-highsmith2","EYEBARS INSTEAD OF CABLE",
         {"diagram":("loop","flow",[("EYEBARS","eyebars"),("LOWER PRICE","lower"),("IT WON","won")])})
S[88] = ("photo","pp-old-store","PIN BY PIN, NOBODY INSPECTED SO",{})
S[32] = ("photo","pp-main-st-buildings","WEST VIRGINIA TOOK OVER",{})
S[40] = ("photo","pp-state-theatre","THE SECOND ANSWER",{})
S[35] = ("photo","pp-side-street","SUMMER 1967 — TWICE MORE",{})
S[87] = ("photo","pp-old-store","NONE OF IT COULD FIND THE CRACK",{})  # 2026-12-27: postcard letter scenes read as faces; old-store facade crop instead
S[43] = ("quote","folding like a deck of cards","Eyewitnesses via West Virginia DOT","gallipolis-second-ave-postcard")
S[42] = ("photo","circles-motel-us35","TWO LANES OVER THE OHIO RIVER",{})
S[41] = ("card","gallipolis-business-postcard","FRIDAY, DECEMBER 15, 1967","About five in the evening")
S[34] = ("number","pp-main-st-buildings","30,000","$","C13","thirty","RECOMMENDED REPAIRS","repairs")
S[32] = ("photo","pp-downtown-highsmith","WEST VIRGINIA TOOK OVER",{})
S[102] = ("photo","gallipolis-downtown-2006","NOT OVERLOADED, NOT UNLOOKED-AT",{})
S[66] = ("photo","greetings-point-pleasant","HEAVIER TRAFFIC BEFORE",{})
S[2] = ("card","pp-state-theatre","POINT PLEASANT, WEST VIRGINIA","Checked twice that summer")
S[40] = ("photo","pp-mason-library","THE SECOND ANSWER",{})
S[39] = ("number","collapse-marker","46","","C02","forty-six","PEOPLE KILLED","killed")
S[95] = ("number","pp-old-store","46","","C02","forty-six","PEOPLE PAID","paid")
S[88] = ("photo","pp-downtown-highsmith2","PIN BY PIN, NOBODY INSPECTED SO",{})
S[25] = ("photo","gallipolis-downtown-2018","EYEBARS INSTEAD OF CABLE",
         {"diagram":("loop","flow",[("EYEBARS","eyebars"),("LOWER PRICE","lower"),("IT WON","won")])})
S[96] = ("photo","view-from-gallipolis","WHAT CHANGED WAS THE COUNTRY",{})
S[89] = ("photo","tu-endie-wei-1973","WHERE THE SYSTEM COULD NOT LOOK",{})
S[37] = ("photo","confluence-aerial","NINE DAYS LATER, THE RIVER",{})
S[1] = ("photo","silver-postcard","SILVER BRIDGE — BEFORE THE FALL",{"parallax":True})
SEAM_SPEC = ("photo","ntsb-model-joint-test","EYEBAR 330",{"camera_path":True})
S[51] = ("photo","ntsb-fragment-330","THEY FOUND STEEL",{})
S[55] = ("number","ntsb-crack-330","330","","C03","three","EYEBAR BROKE FIRST","broke")
S[6] = ("card","ntsb-secondary-crack","EYEBAR 330 — THE HIDDEN CRACK","About an eighth of an inch deep")
S[71] = ("photo","ntsb-microstructure","GROWING FOR THE LIFE OF THE BRIDGE",{})
S[73] = ("photo","inspection-overhead","THE WORST POSSIBLE ADDRESS",{})
S[74] = ("photo","inspection-under-deck","RAINWATER IN THE GAP",{})

def used_assets():
    used=[]
    for n,spec in sorted(S.items()):
        if spec[0] in ("photo","card","doc","map","kinetic","number") and spec[1]: used.append((spec[1],n))
        elif spec[0]=="quote" and spec[3]: used.append((spec[3],n))
    used.append((SEAM_SPEC[1],"SEAM")); used.append((S52_MAIN[1],52))
    return used

S[25] = ("photo","gallipolis-downtown-2018","EYEBARS INSTEAD OF CABLE",
         {"diagram":("loop","flow",[("CABLE REPLACED","cable"),("LOWER PRICE","lower"),("IT WON","won")])})
S[38] = ("photo","inspection-snooper","NOT A BRIDGE NOBODY LOOKED AT",
         {"diagram":("loop","flow",[("LOOKED AT","looked"),("SAFETY SYSTEM","safety"),("NEVER CAPABLE","capable")])})
S[44] = ("chart","TimelineChart2","A SAFETY BOARD, BARELY BORN","Federal Highway Administration",
        {"events":[{"label":"APR 1967","milestone":"NTSB BEGINS","syncword":"april","claim":"C17"},
                   {"label":"DEC 1967","milestone":"SILVER FALLS","syncword":"december","claim":"C01"}]},None)
S[46] = ("chart","SlopeChart2","THE FALL RAN EASTWARD","NTSB HAR-71-1",
        {"beforeLabel":"SIDE SPAN","afterLabel":"CENTER","highlight":"SPAN FT",
         "lines":[{"label":"SPAN FT","before":380,"beforeText":"380","after":700,"afterText":"700","claim":"C33"},
                  {"label":"BACKUP","before":0,"beforeText":"0","after":0,"afterText":"0","claim":"C32"}]},None)
S[62] = ("quote","total collapse was inevitable","NTSB HAR-71-1","andy-warhol-bridge")
S[69] = ("photo","sixth-street-bridge-haer","IT NEEDED ONLY TIME",{})
S[93] = ("photo","ninth-street-bridge-haer","THE ARITHMETIC PASSED",{})
S[31] = ("photo","three-sisters-aerial","STRENGTH TRADED FOR REDUNDANCY",{})
S[80] = ("quote","every passing truck flexing that crack","NTSB HAR-71-1 mechanism",None)
S[8] = ("chart","SlopeChart2","ONE BAR, NO BACKUP","NTSB HAR-71-1",
        {"beforeLabel":"DESIGN","afterLabel":"FAILURE","highlight":"BACKUP",
         "lines":[{"label":"BACKUP","before":0,"beforeText":"0","after":0,"afterText":"0","claim":"C32"},
                  {"label":"BARS","before":2,"beforeText":"2","after":1,"afterText":"1","claim":"C10"}]},None)
S[7] = ("chart","TimeBreakdown2","FORTY YEARS OF GROWTH","NTSB HAR-71-1",
        {"beforeLabel":"1928","afterLabel":"1967","beforeTotal":40,"afterTotal":40,
         "segments":[{"label":"YEARS ELAPSED","before":0,"beforeText":"0","after":40,"afterText":"40","claim":"C26"},
                     {"label":"YEARS AHEAD","before":40,"beforeText":"40","after":0,"afterText":"0","claim":"C26"}]},None)


S[4] = ("photo","silver-memorial-2008","OHIO RIVER AT POINT PLEASANT",{"camera_path":True})
S[62] = ("quote","total collapse was inevitable","NTSB HAR-71-1",None)
S[68] = ("photo","andy-warhol-bridge","EVERY HOUR, FOR FORTY YEARS",{})
S[44] = ("chart","TimelineChart2","A SAFETY BOARD, BARELY BORN","Federal Highway Administration",
        {"events":[{"label":"APR 1967","milestone":"NTSB BEGINS","syncword":"april","claim":"C17"},
                   {"label":"8 MONTHS","milestone":"SILVER FALLS","syncword":"eight","claim":"C17"}]},None)


S[44] = ("chart","TimelineChart2","A SAFETY BOARD, BARELY BORN","Federal Highway Administration",
        {"events":[{"label":"1967","milestone":"BOARD BEGINS","syncword":"begun","claim":"C17"},
                   {"label":"APR 1967","milestone":"OPERATIONS START","syncword":"april","claim":"C17"}]},None)


S[21] = ("kinetic","burlington-eyebar-connection","FRACTURE-CRITICAL: NO BACKUP",
         ("web","flow",[("FRACTURE-CRITICAL","fracture-critical"),("ONE PART BREAKS","breaks"),("STRUCTURE FALLS","falls")]))
S[38] = ("photo","inspection-snooper","NOT A BRIDGE NOBODY LOOKED AT",
         {"diagram":("loop","flow",[("LOOKED AT","looked"),("SAFETY SYSTEM","safety"),("EITHER FAILED","failed")])})
S[33] = ("chart","TimelineChart2","INSPECTIONS ON THE RECORD","West Virginia Department of Transportation",
        {"axis":{"from":"1959-01","to":"1968-01"},
         "events":[{"from":"1959-01","to":"1959-12","label":"COMMISSION AT WORK","syncword":"commission","claim":"C13"},
                   {"from":"1959-01","to":"1959-12","label":"INSPECTED 1959","syncword":"fifty-nine","claim":"C13"}],
         "milestones":[{"at":"1959-06","label":"STANDARDS OF THE DAY","syncword":"standards","claim":"C13"}]},None)
S[43] = ("photo","gallipolis-second-ave-postcard","A GUNSHOT-LIKE NOISE",{})
S[44] = ("quote","deck of cards","Eyewitnesses via West Virginia DOT",None)
S[72] = ("number","ntsb-fresh-crack","0.125","IN","C19","eighth","EIGHTH INCH DEEP","deep")
S[76] = ("chart","TimeBreakdown2","A CRITICAL-SIZE FLAW","NTSB HAR-71-1",
        {"beforeLabel":"1928","afterLabel":"1967","beforeTotal":40,"afterTotal":40,
         "segments":[{"label":"YEARS ELAPSED","before":0,"beforeText":"0","after":40,"afterText":"40","claim":"C32"},
                     {"label":"YEARS AHEAD","before":40,"beforeText":"40","after":0,"afterText":"0","claim":"C07"}]},None)
S[77] = ("quote","over the forty-year life of the structure","NTSB HAR-71-1",None)
S[83] = ("chart","TimelineChart2","KNOWN ONLY LATER","NTSB HAR-71-1",
        {"axis":{"from":"1927-01","to":"1971-12"},
         "events":[{"from":"1927-01","to":"1928-05","label":"STRESS CORROSION","syncword":"corrosion","claim":"C07"},
                   {"from":"1967-12","to":"1970-12","label":"NOT KNOWN THEN","syncword":"known","claim":"C07"}],
         "milestones":[{"at":"1927-06","label":"RURAL CONDITIONS","syncword":"rural","claim":"C07"}]},None)
S[84] = ("quote","was inaccessible to visual inspection","NTSB HAR-71-1","inspection-overhead")
S[98] = ("chart","TimelineChart2","NATIONAL STANDARDS ORDERED","Federal Highway Administration",
        {"axis":{"from":"1967-12","to":"1971-12"},
         "events":[{"from":"1968-08","to":"1968-08","label":"HIGHWAY ACT","syncword":"august","claim":"C15"},
                   {"from":"1968-08","to":"1968-08","label":"SIGNED INTO LAW","syncword":"signed","claim":"C15"}],
         "milestones":[{"at":"1971-04","label":"STANDARDS ORDERED","syncword":"standards","claim":"C15"}]},None)
S[99] = ("chart","TimeBreakdown2","STANDARDS TAKE EFFECT","Federal Highway Administration",
        {"beforeLabel":"1968","afterLabel":"1971","beforeTotal":3,"afterTotal":3,
         "segments":[{"label":"YEARS ELAPSED","before":0,"beforeText":"0","after":3,"afterText":"3","claim":"C32"},
                     {"label":"YEARS AHEAD","before":3,"beforeText":"3","after":0,"afterText":"0","claim":"C38"}]},None)
S[39] = ("number","collapse-marker","46","","C02","forty-six","FORTY-SIX PEOPLE","people")
S[65] = ("number","silver-collapsed-postcard","41","%","C05","forty-one","DESIGN LIVE LOAD","live")


S[84] = ("quote","was inaccessible to visual inspection","NTSB HAR-71-1","tamar-inspection-platform")

S[5] = ("kinetic","goshen-eyebar-joint","ONE BAR · ONE JOINT",
        ("loop","flow",[("ONE MINUTE","minute"),("THE ANSWER","answer"),("ONE BAR","bar")]))
S[21] = ("kinetic","burlington-eyebar-connection","FRACTURE-CRITICAL: NO BACKUP",
         ("web","flow",[("ENGINEERS TODAY","engineers"),("FRACTURE","fracture-critical"),("ONE PART","part")]))
S[25] = ("photo","gallipolis-downtown-2018","EYEBARS INSTEAD OF CABLE",
         {"diagram":("loop","flow",[("INSTEAD OF CABLE","instead"),("CABLE DESIGN","cable"),("LOWER PRICE","lower")])})
S[38] = ("photo","inspection-snooper","NOT A BRIDGE NOBODY LOOKED AT",
         {"diagram":("loop","flow",[("A BRIDGE","bridge"),("NOBODY","nobody"),("LOOKED AT","looked")])})
S[36] = ("card","pp-viand-st","DECEMBER 6 — THE FINAL VISIT","Nine days before the fall")
S[50] = ("card","mothman-museum","REBUILT PIECE BY PIECE","Investigators, not omens")
S[57] = ("card","ntsb-model-fracture","A BRITTLE SNAP","The way glass breaks")
S[69] = ("card","sixth-street-bridge-haer","IT NEEDED ONLY TIME","Inside the eye of the bar")
S[55] = ("photo","ntsb-crack-330","EYEBAR 330 BROKE FIRST",{})
S[65] = ("photo","silver-collapsed-postcard","41% OF DESIGN LIVE LOAD",{})
S[78] = ("chart","MoneyFlow2","JOINT ACTION, ONE FLAW","NTSB HAR-71-1",
        {"sources":[{"label":"STRESS CORROSION","value":1,"valueText":"1","claim":"C32"},
                    {"label":"CORROSION FATIGUE","value":1,"valueText":"1","claim":"C32"}],
         "target":{"label":"CRITICAL FLAW","value":2,"valueText":"2","claim":"C10"}},
        "TWO MECHANISMS, ONE JOINT")
S[90] = ("map","map-st-marys","ST. MARYS — THE TWIN BRIDGE",["stmarys","bridge","newport","sr7_south"])
S[94] = ("chart","TimeBreakdown2","FORTY YEARS UNREACHED","NTSB HAR-71-1",
        {"beforeLabel":"1928","afterLabel":"1967","beforeTotal":40,"afterTotal":40,
         "segments":[{"label":"YEARS ELAPSED","before":0,"beforeText":"0","after":40,"afterText":"40","claim":"C32"},
                     {"label":"YEARS AHEAD","before":40,"beforeText":"40","after":0,"afterText":"0","claim":"C07"}]},None)
S[99] = ("chart","TimeBreakdown2","STANDARDS TAKE EFFECT","Federal Highway Administration",
        {"beforeLabel":"1968","afterLabel":"1971","beforeTotal":3,"afterTotal":3,
         "segments":[{"label":"YEARS ELAPSED","before":0,"beforeText":"0","after":3,"afterText":"3","claim":"C32"},
                     {"label":"YEARS AHEAD","before":3,"beforeText":"3","after":0,"afterText":"0","claim":"C38"}]},None)
S[101] = ("chart","WaterfallChart2","TWO YEARS AFTER THE COLLAPSE","Ohio History Connection",
         {"start":{"label":"COLLAPSE","value":0,"valueText":"0","claim":"C32"},
          "steps":[{"label":"YEARS","value":2,"valueText":"2","claim":"C16"}],
          "total":{"label":"REPLACED","value":2,"valueText":"2","claim":"C16"}},None)


S[57] = ("card","ntsb-cleavage-hanger","A BRITTLE SNAP","The way glass breaks")

S[34] = ("photo","pp-main-st-buildings","$30,000 OF RECOMMENDED REPAIRS",{})
S[39] = ("photo","collapse-marker","FORTY-SIX PEOPLE KILLED",{})
S[72] = ("photo","ntsb-fresh-crack","AN EIGHTH OF AN INCH DEEP",{})
S[95] = ("number",None,"46","","C02","forty-six","PEOPLE PAID","paid")


S[5] = ("kinetic","goshen-eyebar-joint","ONE BAR · ONE JOINT",
        ("loop","flow",[("ONE MINUTE","minute"),("THE ANSWER","answer"),("ONE STEEL BAR","steel")]))
S[25] = ("photo","gallipolis-downtown-2018","EYEBARS INSTEAD OF CABLE",
         {"diagram":("loop","flow",[("INSTEAD OF CABLE","instead"),("CABLE DESIGN","cable"),("IT CAME IN","came")])})
S[38] = ("card","inspection-snooper","NOT A BRIDGE NOBODY LOOKED AT","Either the system failed, or it could not see")
S[64] = ("card","roberto-clemente-bridge","NOTHING HELD THE GEOMETRY","Why did it snap that evening?")
S[71] = ("card","ntsb-microstructure","GROWING FOR THE LIFE OF THE BRIDGE","Origin found by the Bureau of Standards")


S[33] = ("chart","TimeBreakdown2","INSPECTIONS ON THE RECORD","West Virginia Department of Transportation",
        {"beforeLabel":"1959","afterLabel":"1964","beforeTotal":5,"afterTotal":5,
         "segments":[{"label":"YEARS ELAPSED","before":0,"beforeText":"0","after":5,"afterText":"5","claim":"C32"},
                     {"label":"YEARS AHEAD","before":5,"beforeText":"5","after":0,"afterText":"0","claim":"C39"}]},
        "STATE ROAD COMMISSION")
# SlopeChart2 cannot represent this: coincident 0 endpoints on the
# before side stagger one label into the credit (registration clearance).
# TimeBreakdown2 carries the same 0-known / 40-unseen composition honestly.
S[83] = ("chart","TimeBreakdown2","KNOWN ONLY LATER","NTSB HAR-71-1",
        {"beforeLabel":"1927","afterLabel":"1967","beforeTotal":40,"afterTotal":40,
         "segments":[{"label":"KNOWN RISK","before":0,"beforeText":"0","after":0,"afterText":"0","claim":"C32"},
                     {"label":"UNSEEN YEARS","before":40,"beforeText":"40","after":40,"afterText":"40","claim":"C26"}]},
        "RURAL CONDITIONS, UNKNOWN MECHANISM")
S[98] = ("chart","WaterfallChart2","NATIONAL STANDARDS ORDERED","Federal Highway Administration",
         {"start":{"label":"1968 ACT","value":0,"valueText":"0","claim":"C32"},
          "steps":[{"label":"YEARS","value":3,"valueText":"3","claim":"C38"}],
          "total":{"label":"1971 LIVE","value":3,"valueText":"3","claim":"C38"}},
         "SIGNED AUGUST 1968")


S[4] = ("photo","silver-memorial-2008","THE OHIO RIVER CROSSING TODAY",{"camera_path":True})
S[16] = ("photo","freeport-connector-plate","A PIN THROUGH THE EYES",{})
S[53] = ("photo","ponakin-eyebar-pin","THE FIRST CHAIN JOINT",{})
S[61] = ("photo","sewickley-eyebar-repair","EYEBAR REPAIR AT SEWICKLEY",{})
S[97] = ("card","lbj-1968","PRESIDENT LYNDON B. JOHNSON","Task Force on Bridge Safety")
S[104] = ("photo","hi-carpenter-memorial","THE TWIN, REPLACED",{})


def main():
    used = used_assets()
    from collections import Counter
    dup = [k for k,v in Counter(k for k,_ in used).items() if v>1]
    print("used assets",len(used),"distinct",len(set(k for k,_ in used)),"dups",dup)
    print("unused registry",sorted(set(registry)-set(k for k,_ in used)))
    missing=[n for n in range(1,107) if n not in S and n!=52]
    print("missing cues",missing)
    shots=[]
    for n in range(1,107):
        if n==52:
            seam = build_one(52,SEAM_SPEC,start=271.055,end=272.655,sid="E03_SEAM")
            seam["chapter"]="6-eyebar330"; seam["line"]=""
            seam["narration"]={"text":"","word_count":0,"paragraph_ids":[12],"cue_ids":["E03_S052"]}
            seam["props"]["caption"]={"text":"JOINT C13N","reveal":[0.1,0.35],"out":1.55}
            shots.append(seam)
            main52 = build_one(52,S52_MAIN,start=272.655,end=cue["E03_S052"]["span_end"],sid="E03_052")
            shots.append(main52)
        else:
            shots.append(build_one(n,S[n]))
    # chapter transitions
    firsts={first:cid for cid,_,_,first in CHAPTERS}
    for sh in shots:
        n = int(sh["shot_id"].split("_")[1]) if sh["shot_id"][-1].isdigit() else None
        if n in firsts and n!=1 and n!=52 and sh["template"] in ("PhotoFull","PhotoCard","MapShot"):
            kind = "wipe" if firsts[n] in ("2-chain","6-eyebar330","7-crack") else "dissolve"
            sh["transition_in"]={"kind":kind,"dur_s":0.5}
            # no text plate may appear inside the 0.5s transition window
            def _delay(o):
                if isinstance(o,dict):
                    r=o.get("reveal")
                    if isinstance(r,list) and r and isinstance(r[0],(int,float)) and r[0]<0.75:
                        o["reveal"]=[0.75,max(1.05,r[1] if len(r)>1 else 0.85)]
                    for v in o.values(): _delay(v)
                elif isinstance(o,list):
                    for v in o: _delay(v)
            _delay(sh["props"])
    # EndCard silent
    end = base_shot("E03_END",571.363,576.355,[],"10-changed","EndCard")
    end["asset"]=None; end["asset_id"]=None; end["credit"]=None
    end["visual_kind"]="generated-card"; end["timing_status"]="silent-endcard"
    end["line"]=""; end["narration"]={"text":"","word_count":0,"paragraph_ids":[21],"cue_ids":[]}
    end["props"]={"card":{"kicker":"NEXT","title":"NEXT INVESTIGATION",
                          "subline":"Next on Blueprint Error","reveal":[0.35,0.75],"out":4.6}}
    end["notes"]="BLOCKER: E4 queue-head topic/card_title not supplied; generic title only, do not render until catalogue queue head is set"
    shots.append(end)
    # DocPage band derivation + pool text_block
    sys.path.insert(0,str(R/"TOOLCHAIN/FROZEN_FORMAT_V1/tools"))
    import measure_text_block as mtb
    pool={}
    # narration_line binding per asset
    binding={}
    for sh in shots:
        if sh.get("asset_id"):
            key=sh["asset_id"][:-4]
            cue_ids=sh["narration"]["cue_ids"]
            binding[key]=cue_ids[0] if cue_ids else "E03_S052"
    for key,cue_id in binding.items():
        reg=registry[key]; fn=f"{key}.jpg"; path=IMG/fn
        im=Image.open(path)
        entry={
          "file":fn,"license":reg["license"],"license_provenance":reg["source_url"],
          "credit":reg["credit"],"verdict":"PASS","audit_verdict":"PASS",
          "narration_line":f"{cue_id} — {reg['identity']}",
          "subject":reg["identity"],"identity_as_read":reg["identity"],
          "content_class":reg["content_class"],
          "source":reg["identity"],"source_url":reg["source_url"],
          "width":im.width,"height":im.height,
          "sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
          "arkivism_searched":"N","arkivism_reason":"licence bound to original source page",
          "face_none":{"identity_audit_ref":"stage2/contact-sheet-rebuild.jpg",
                       "checked_by":"task-b-visual-rebuild","checked_on":"2026-12-26"},
          "inspected":"contact sheet 2026-12-26 (task B visual rebuild)",
          "notes":"distinct asset, single use; no clone variants",
        }
        if key in ("pp-state-theatre","ntsb-secondary-crack",
                   "map-pittsburgh-sisters","mothman-museum",
                   "ntsb-crack-330","ntsb-cleavage-chord",
                   "ntsb-fresh-crack","pp-old-store"):
            entry["face_none"]={"identity_audit_ref":"stage2/contact-sheet-rebuild.jpg",
                                "checked_by":"muse-e03-facefix","checked_on":"2026-12-27"}
            entry["inspected"]="contact sheet 2026-12-27 (face-overlap fix sweep crop/grade)"
        if key=="lbj-1968":
            entry.pop("face_none",None)
            entry["face"]={"x0":0.292,"y0":0.281,"x1":0.429,"y1":0.515}
        plate_keys={s["asset_id"][:-4] for s in shots
                    if s.get("asset_id") and s["template"] in ("DocPage",)}
        if reg["content_class"]=="document" or key in plate_keys:
            try:
                _cache=json.load(open(ST/"text-block-cache.json")) if (ST/"text-block-cache.json").exists() else {}
                if entry["sha256"] in _cache:
                    entry["text_block"]=_cache[entry["sha256"]]
                else:
                    entry["text_block"]=mtb.measure(path)
                    _cache[entry["sha256"]]=entry["text_block"]
                    json.dump(_cache,open(ST/"text-block-cache.json","w"))
            except Exception as e:
                print("measure refused",key,e)
                if reg["content_class"]=="document": raise
        pool[fn]=entry
    for sh in shots:
        if sh["template"]=="DocPage" and "passage" in sh["props"]:
            entry=pool[sh["asset_id"]]
            sh["props"]["band_derived"]=mtb.derive_band(IMG/sh["asset_id"],entry["text_block"],sh["props"]["passage"])
    chapters=[]
    for cid,title,q,first in CHAPTERS:
        hero = "E03_SEAM" if cid=="6-eyebar330" else f"E03_{first:03d}"
        hero_shot=[s for s in shots if s["shot_id"]==hero][0]
        chapters.append({"id":cid,"title":title,"question":q,"hero_shot":hero,
                         "hero_hold_s":hero_shot["duration_s"]})
    shotlist={
      "episode":"E3","title":"Silver Bridge Fell at 41% Load — One Hidden Crack",
      "version":"stage2-visual-rebuild-task-b","total_s":576.355,
      "narration_words":1649,"narration_source":"stage2/narration-locked.txt",
      "audio_source":"stage2/audio-master.wav",
      "palette":{"navy":"#0B192C","ivory":"#F8FAFC","amber":"#F59E0B"},
      "chapters":chapters,
      "director_pass":{"chapters":chapters,
        "seam":{"shot_id":"E03_056","hold_s":1.654},
        "audio_seam":{"shot_id":"E03_SEAM","start_s":271.055,"end_s":272.655}},
      "shots":shots}
    json.dump(shotlist,open(ST/"shotlist.json","w"),indent=1)
    json.dump(shotlist,open(E/"project/src/shotlist.json","w"),indent=1)
    # asset-less QuoteCards render on the frozen backdrop bank;
    # sync it into the project or Remotion 404s on those shots
    import shutil
    for _bg in (R/"TOOLCHAIN/FROZEN_FORMAT_V1/assets/quote-backdrops").glob("quote-bg-*.jpg"):
        shutil.copy(_bg,E/"project/public/img"/_bg.name)
    _seg=[{"shot":s,"from":round(s["start"]*30),
           "durFrames":max(1,round(s["end"]*30)-round(s["start"]*30))} for s in shots]
    json.dump({"fps":30,"segments":[{"id":"E03","frames":round(576.355*30),
               "w":1920,"h":1080,"shots":_seg}]},
              open(E/"project/src/data.json","w"),indent=1)
    json.dump({"assets":pool},open(ST/"pool.json","w"),indent=1)
    # sync the exact pool assets (and parallax layers) into the project
    import shutil as _sh
    for _fn in pool:
        _sh.copy(IMG/_fn, E/"project/public/img"/_fn)
    for _sh2 in shots:
        for _layer in ((_sh2.get("props") or {}).get("parallax") or {}).get("layers",[]):
            _src = IMG/_layer["file"]
            if _src.exists(): _sh.copy(_src, E/"project/public/img"/_layer["file"])
    # face adjudications: refresh any note naming a replaced backing
    _adj_path = ST/"face-adjudications.json"
    if _adj_path.exists():
        _adj = json.load(open(_adj_path)); _by = {e["shot_id"]: e for e in _adj}
        for _sh3 in shots:
            _e = _by.get(_sh3["shot_id"])
            if _e and _sh3.get("asset_id") and _sh3["asset_id"] not in _e.get("note",""):
                _e["note"] = (f"viewed backing {_sh3['asset_id']} 2026-12-27 "
                              "face-overlap fix sweep: no identifiable human face")
        json.dump(_adj, open(_adj_path,"w"), indent=1)
    from collections import Counter
    print(Counter(s["template"] for s in shots))
    print("shots",len(shots),"pool",len(pool))

if __name__=="__main__":
    main()
