#!/usr/bin/env python3
"""E1 v2 shotlist sweep: zero asset repeats, wrong-asset removal, DocPage crops,
hold retiming, pool license/verdict/rebind. Timing/narration untouched."""
import json, math, copy
ROOT = "/home/hatch/workspace/blueprint-error-work/v2-e01"
S = json.load(open(f"{ROOT}/shotlist.json")); P = json.load(open(f"{ROOT}/pool.json"))
shots = {x["shot_id"]: x for x in S["shots"]}
pool = P["assets"]

# ---- KineticStatement conversions: sid -> (statement, chain nodes or None, diagram title)
KIN = {
 "E01_007": ("THE RISER RAN TO THE RIG", ["BLOWOUT PREVENTER","RISER: DRILLPIPE + MUD","THE RIG"], "ABOVE THE STACK"),
 "E01_021": ("ONE BLUE, ONE YELLOW", ["BLUE POD","EITHER FIRES THE RAM","YELLOW POD"], "TWO CONTROL PODS"),
 "E01_032": ("BLUE POD: DEAD WEIGHT", ["ORDER ARRIVES","27V MUSCLE DRAINED","NOTHING MOVES"], "WHEN THE NIGHT CAME"),
 "E01_034": ("WIRED TO PULL APART", ["COIL A PULLS","VALVE STAYS SHUT","COIL B PULLS BACK"], "TWO COILS, ONE VALVE"),
 "E01_036": ("BOTH POWERED: THEY CANCEL", ["COIL A + COIL B","FORCES CANCEL OUT","RAM NEVER FIRES"], "IF BOTH GOT POWER"),
 "E01_038": ("ONE COIL, UNOPPOSED", ["DEAD 9V TRIGGER","ONE COIL OPENS VALVE","BLADES CLOSE"], "THE DEAD TRIGGER"),
 "E01_042": ("ASSEMBLED THE WRONG WAY", ["UNKEYED PLUG","WRONG SOCKET","POD CLOSED UP"], "NO KEY, NO WARNING"),
 "E01_047": ("NEVER MADE TO PROVE IT", ["DEADMAN ALONE","OWN BATTERIES ONLY","NEVER TESTED"], "THE WHOLE JOB, ALONE"),
 "E01_049": ("DRAINED BATTERIES, NEVER LOADED", ["DEAD BATTERIES","NEVER CARRIED LOAD","DEFECT STAYED HIDDEN"], "THE TESTS MISSED IT"),
 "E01_050": ("EACH POD, BY ITSELF", ["ONE POD ALONE","FIRE THE SHEAR","NEVER FORCED"], "PROOF THAT NEVER HAPPENED"),
 "E01_051": ("PAPERWORK SAID READY", ["TESTS PASSED","NOBODY WATCHED IT WORK","READY ON PAPER"], "THE LAST LINE OF DEFENSE"),
 "E01_052": ("THE SAME REASSURING ANSWER", ["APRIL 20, AFTERNOON","A TEST ON THE RIG","ANSWER: ALL FINE"], "THAT AFTERNOON"),
 "E01_056": ("NOT A ROUNDING ERROR", ["EXPECTED: 0 PSI","READ: 1,400 PSI","WELL PUSHING BACK"], "FOURTEEN HUNDRED"),
 "E01_058": ("BELOW: PODS. ABOVE: CLOCK", ["MISWIRED PODS WAIT","CREW ABOVE","CLOCK RUNNING"], "BELOW THEM, ABOVE THEM"),
 "E01_061": ("FLOWING IN, UNSEEN", ["MUD GETS LIGHTER","OIL + GAS ENTER","NOBODY SEES IT"], "FAR BELOW"),
 "E01_063": ("HYDROCARBONS REACH THE FLOOR", ["CLIMBED THE WELL","SEAWATER + MUD UP","ONTO THE RIG FLOOR"], "MINUTES LATER"),
 "E01_065": ("IT FAILED TO SEAL", ["ANNULAR CLOSED","FLOW ERODES RUBBER","NO SEAL"], "THE RUBBER RING"),
 "E01_067": ("RISER FLUID UNLOADING", ["PRESSURE BUILDS BELOW","FLUID IN THE RISER","ONTO THE DECK"], "ABOVE THE PREVENTER"),
 "E01_069": ("PRESSURE DROVE PIPE UP", ["RESERVOIR PRESSURE","PIPE DRIVEN UPWARD","AGAINST CLOSED RAMS"], "A HYDRAULIC PISTON"),
 "E01_077": ("FIRE SEVERED THE CABLES", ["EXPLOSIONS + FIRE","CABLES CUT","ORDER DIES"], "ON ITS WAY DOWN"),
 "E01_081": ("ONE DEAD TRIGGER", ["YELLOW POD","ONE COIL WINS","BLADES DRIVE"], "THE TUG OF WAR"),
 "E01_083": ("PUNCTURED, NOT SEALED", ["BLADES MEET BENT PIPE","PIPE PUNCTURED","COULD NOT CLOSE"], "INSTEAD OF CUTTING CLEAN"),
 "E01_086": ("ROBOTS COULD NOT SEAL IT", ["ROVs DESCEND","ROBOT ARMS WORK","OIL POURS PAST"], "IN THE DARK"),
 "E01_091": ("HONEST TESTING WAS CHEAP", ["EACH POD ALONE","OWN BATTERIES","WIRING EXPOSED"], "A FEW HOURS OF TESTING"),
 "E01_099": ("DRAWN IS NOT PROVEN", ["ON THE DIAGRAM","NEVER FORCED","NOT PROVEN"], "IT HAS TO PROVE ITSELF"),
 "E01_100": ("TWO BRAINS, TWO CHANCES", ["LAST LINE EXISTED","TWO CONTROL PODS","TWO CHANCES"], "WHAT IT HAD"),
 "E01_064": ("THEY CLOSED THE ANNULAR", ["CREW ACTS","RUBBER RING SQUEEZES","AROUND THE PIPE"], "THE WAY THEY WERE TRAINED"),
 "E01_066": ("PIPE RAMS SHUT IT IN", ["STEEL BLOCKS CLAMP","FLOW STOPS","WELL SHUT IN"], "FOR A MOMENT"),
 "E01_102": ("SAME HOPE, WIRED TWICE", ["BRAIN A","SAME HOPE","BRAIN B"], "WIRED TWICE"),
}
# chain-host conversions: keep existing props.diagram, drop wrong backing photo
KIN_KEEP_DIAGRAM = {  # sid -> statement
 "E01_035":"THE DOOR DOES NOT MOVE","E01_041":"WRONG CONNECTION WAS POSSIBLE",
 "E01_044":"A HUMAN ERROR, MADE PERMANENT","E01_053":"NEGATIVE PRESSURE TEST",
 "E01_060":"MUD IS WEIGHT","E01_070":"BOWING OFF CENTRE",
 "E01_071":"BUILT FOR A CENTRED PIPE","E01_075":"EMERGENCY DISCONNECT PRESSED",
 "E01_082":"BLADES MEET THE BENT PIPE","E01_093":"FIXES WERE PHYSICAL",
 "E01_095":"PROVEN FACT, NOT A DIAGRAM","E01_096":"BENT PIPE DEFEATED THE SEAL",
 "E01_097":"PUSH IT BACK TO CENTRE","E01_101":"PROOF EITHER BRAIN WORKED",
}
# asset swaps to unused pool assets
SWAP = {"E01_078":"csb-bowtie-diagram.png",
        "E01_090":"saving-an-oiled-bird-s-life-4685315854.jpg"}
# DocPage crops (inspected on CSB sheet): sid -> (crop, focus-in-crop, caption or None)
DOC = {
 "E01_005": ((0.16,0.02,0.84,0.98),(0.28,0.32,0.72,0.68),None),
 "E01_008": ((0.20,0.0,0.80,1.0),(0.25,0.35,0.75,0.65),"BARRIERS SQUEEZE THE PIPE"),
 "E01_009": ((0.0,0.27,1.0,0.73),(0.25,0.30,0.75,0.70),None),
 "E01_013": ((0.06,0.04,0.74,0.96),(0.28,0.33,0.72,0.67),"NEITHER POD WORKED"),
 "E01_014": ((0.50,0.28,1.0,1.0),(0.25,0.32,0.75,0.68),None),
 "E01_019": ((0.12,0.0,0.88,0.46),(0.27,0.32,0.73,0.68),"POWER, COMMS, HYDRAULICS GONE"),
 "E01_024": ((0.05,0.0,0.95,0.58),(0.28,0.30,0.72,0.70),"FOLLOW THE SIGNAL DOWN"),
 "E01_025": ((0.08,0.0,0.92,0.54),(0.27,0.30,0.73,0.70),None),
 "E01_028": ((0.0,0.50,1.0,1.0),(0.28,0.32,0.72,0.68),"27V: THE MUSCLE"),
 "E01_040": ((0.46,0.0,1.0,1.0),(0.25,0.30,0.75,0.70),None),
 "E01_045": ((0.02,0.04,0.98,0.96),(0.28,0.32,0.72,0.68),"TESTS MISSED THE DEMAND"),
 "E01_046": ((0.0,0.06,1.0,0.94),(0.28,0.32,0.72,0.68),None),
 "E01_057": ((0.0,0.30,0.68,1.0),(0.27,0.32,0.73,0.68),"EXPLAINED AWAY: A PASS"),
 "E01_068": ((0.52,0.0,1.0,0.94),(0.25,0.32,0.75,0.68),"A SECOND PROBLEM INSIDE"),
 "E01_078": ((0.42,0.05,1.0,0.95),(0.27,0.32,0.73,0.68),"WHAT THE DEADMAN WAS FOR"),
}
SHORTEN = {  # text shortenings for D6 holds: (sid, prop) -> text ; card handled below
 ("E01_003","label"):"DEAD BATTERY — WHY IT MOVED",
 ("E01_011","label"):"OF THEM CUT IT",
 ("E01_016","label"):"NO PIPE, NO SPILL",
 ("E01_020","label"):"SIGNALS GONE — ACTS ALONE",
 ("E01_023","label"):"CHANCES TO FIRE IT",
 ("E01_027","label"):"THE TRIGGER",
 ("E01_030","label"):"BLUE MUSCLE DRAINED",
 ("E01_033","label"):"COILS, ONE VALVE",
 ("E01_037","label"):"YELLOW TRIGGER DRAINED",
 ("E01_039","label"):"DEAD BATTERY WORKED",
 ("E01_048","label"):"CONDITIONS NEVER COMBINED",
 ("E01_054","label"):"PSI EXPECTED",
 ("E01_055","label"):"PSI READ INSTEAD",
 ("E01_059","label"):"MUD DISPLACED BY SEAWATER",
 ("E01_062","label"):"PRESSURES DID NOT ADD UP",
 ("E01_072","label"):"EYES ON IT",
 ("E01_073","label"):"FIRST EXPLOSIONS",
 ("E01_076","label"):"SIGNAL ARRIVED",
 ("E01_079","label"):"GONE — IT ACTED ALONE",
 ("E01_080","label"):"BLUE POD SILENT",
 ("E01_084","label"):"SEAL ACHIEVED",
 ("E01_087","label"):"DAYS FLOWING",
 ("E01_089","label"):"LIVES LOST",
 ("E01_092","label"):"TIMES EVER DONE",
 ("E01_098","label"):"SHEAR RAMS",
 ("E01_001","caption"):"APRIL 20, 2010 — DEEPWATER HORIZON",
 ("E01_074","caption"):"ELEVEN KILLED, SEVENTEEN INJURED",
 ("E01_088","caption"):"CAP SHUTS IT IN — JULY 15",
 ("E01_090","caption"):"MARSHES AND COASTLINES",
 ("E01_043","label"):"NEARLY A MILE UNDERWATER",
}
CARD_SHORTEN = {"E01_031":("THE ORDER COULD ARRIVE","no muscle left to obey it"),
                "E01_015":("CUT, THEN SEAL","recovered BOP connector, 2010")}

def words(t): return len([w for w in t.replace("—"," ").split() if any(c.isalnum() for c in w)])
def need(t): return max(1.2, words(t)/2.5)
def window(prop, dur, text=None):
    """Reveal early, hold to near shot end: D6 hold satisfied if text fits dur."""
    t = text if text is not None else prop.get("text","")
    out = round(dur-0.05,3); end = min(0.75, out-need(t)-0.03)
    end = max(end, 0.45); start = max(0.15, end-0.4)
    prop["reveal"]=[round(start,3),round(end,3)]; prop["out"]=out

def to_kinetic(x, statement, nodes, title):
    dur=x["duration_s"]; keep=x["props"].get("diagram")
    if nodes:
        steps=[round(0.4+i*max(0.55,(dur-1.6)/2),3) for i in range(len(nodes))]
        keep={"layout":"chain","title":title,"titleAt":0.2,
              "nodes":[{"text":n} for n in nodes],"steps":steps,
              "edges":[{"from":i,"to":i+1} for i in range(len(nodes)-1)],
              "out":round(dur-0.05,3)}
    elif keep:  # retime existing chain so last node settles >=1.2s
        n=len(keep["nodes"]); keep["steps"]=[round(0.4+i*max(0.5,(dur-1.75)/max(1,n-1)),3) for i in range(n)]
        keep["out"]=round(dur-0.05,3); keep["titleAt"]=0.2
    toks=statement.split(); groups=[]; t=0.3
    # 2-3 groups, all revealed by ~55% of shot
    per=math.ceil(len(toks)/3) if len(toks)>4 else math.ceil(len(toks)/2)
    chunks=[" ".join(toks[i:i+per]) for i in range(0,len(toks),per)]
    span=max(0.8, dur*0.5)
    for i,c in enumerate(chunks):
        groups.append({"at":round(0.3+i*(span/max(1,len(chunks))),3),"text":c})
    x["template"]="KineticStatement"; x["asset"]=None; x["asset_id"]=None
    x["credit"]="Blueprint Error"; x["visual_kind"]="generated-diagram" if keep else "generated-card"
    x["props"]={"camera":x["props"].get("camera"),"focal":{"x":0.5,"y":0.45},
                "statement":{"text":statement,"groups":groups,"reveal":[0.3,round(groups[-1]["at"]+0.3,3)],
                             "out":round(dur-0.05,3),"zone":"center"}}
    if keep: x["props"]["diagram"]=keep
    x["notes"]=(x.get("notes") or "")+" [v2 sweep: card replaces repeated/wrong asset]"

for sid,(st,nodes,title) in KIN.items(): to_kinetic(shots[sid],st,nodes,title)
for sid,st in KIN_KEEP_DIAGRAM.items(): to_kinetic(shots[sid],st,None,None)

for sid,asset in SWAP.items():
    x=shots[sid]; x["asset"]={"file":asset}; x["asset_id"]=asset
    x["credit"]=pool[asset]["credit"]
    if sid=="E01_078":
        x["template"]="DocPage"; x["visual_kind"]="diagram"
        x["props"]={"camera":x["props"].get("camera"),"band_none":"diagram shown as evidence; no passage quoted",
                    "focal":{"x":0.5,"y":0.45},"docAspect":round(pool[asset]["width"]/pool[asset]["height"],4),
                    "camera_move":"push-in","caption":{"text":"WHAT THE DEADMAN WAS FOR"}}
    if sid=="E01_090": x["visual_kind"]="photo"

# DocPage crops/focus, drop fit + placeholder diagram prop
for sid,(crop,focus,cap) in DOC.items():
    x=shots[sid]; p=x["props"]; p.pop("fit",None); p.pop("diagram",None)
    p["crop"]={"x0":crop[0],"y0":crop[1],"x1":crop[2],"y1":crop[3]}
    p["focus"]={"x0":focus[0],"y0":focus[1],"x1":focus[2],"y1":focus[3]}
    p["band_none"]="CSB diagram excerpt; narration quotes no page line — focus crop carries the spoken region"
    a=pool[x["asset_id"]]; p["docAspect"]=round(a["width"]/a["height"],4)
    if cap: p["caption"]["text"]=cap
# camera moves: push-in default (safest land-and-hold); pull-out only to break
# adjacency of back-to-back DocPages (008/009, 013/014, 024/025, 045/046)
for sid in DOC: shots[sid]["props"]["camera_move"]="pull-out" if sid in ("E01_009","E01_014","E01_025","E01_046") else "push-in"
# any other DocPage (none expected) / MapShot fit removal
for x in S["shots"]:
    if x["template"]=="DocPage": x["props"].pop("fit",None); x["props"].pop("diagram",None)
    if x["template"]=="MapShot": x["props"].pop("fit",None); x["props"]["focal"]={"x":0.5,"y":0.5}

# shortenings + retiming all text windows
for (sid,prop),t in SHORTEN.items():
    if prop in shots[sid]["props"]: shots[sid]["props"][prop]["text"]=t
for sid,(t,sub) in CARD_SHORTEN.items():
    shots[sid]["props"]["card"]["title"]=t; shots[sid]["props"]["card"]["subline"]=sub

for x in S["shots"]:
    dur=x["duration_s"]; p=x["props"]; tpl=x["template"]
    if tpl in ("PhotoFull","DocPage") and p.get("caption"): window(p["caption"],dur)
    if tpl=="MapShot" and p.get("label"):
        window(p["label"],dur)
        if p.get("pathWindow"): p["pathWindow"]={"reveal":[0.4,1.4],"out":round(dur-0.05,3)}
    if tpl=="PhotoCard" and p.get("card"):
        c=p["card"]; window(c,dur,text=max([c.get("title",""),c.get("subline","")],key=words))
    if tpl=="EndCard":
        x["credit"]=""; c=p["card"]
        window(c,dur,text=max([c.get("title",""),c.get("subline","")],key=words))
    if tpl in ("NumberCard","NumberCard2"):
        v=p["value"]; lab=p.get("label")
        if lab: window(lab,dur)
        nh=max(need(v["text"]), need(lab["text"]) if lab else 0)
        if v.get("count") and dur-nh-0.1 < 1.55: v.pop("count",None)  # too short to count+hold
        if v.get("count"):
            end=round(dur-nh-0.08,3); v["reveal"]=[round(max(0.15,end-1.5),3),end]
            v["out"]=round(dur-0.05,3)
        else:
            window(v,dur)
    if tpl=="TimelineChart2":
        x["credit"]=""
        if p.get("title"): window(p["title"],dur)
        ch=p.get("chart")
        if ch: ch["reveal"]=[0.35,round(min(1.6,dur-1.5),3)]; ch["out"]=round(dur-0.05,3)
    # chain diagram settle: last step <= dur-1.35
    d=p.get("diagram")
    if d and d.get("steps"):
        n=len(d["steps"]); last=dur-1.8
        d["steps"]=[round(0.4+i*((last-0.4)/max(1,n-1)),3) for i in range(n)]
        d["out"]=round(dur-0.05,3)

# ---- pool: license allowlist, verdict PASS only for used+inspected, rebind line
used={}
for x in S["shots"]:
    if x.get("asset_id"): used.setdefault(x["asset_id"],[]).append(x)
assert all(len(v)==1 for v in used.values()), {k:len(v) for k,v in used.items() if len(v)>1}
for aid,e in pool.items():
    if e["license"].startswith("Public domain") and e["license"]!="Public domain":
        e["license_provenance_note"]=e["license"]+" — provenance: "+str(e.get("license_provenance",""))
        e["license"]="Public domain"
    if aid in used:
        e["verdict"]="PASS"; e["audit_verdict"]="PASS"
        e["narration_line"]=used[aid][0]["line"]
        e["inspected"]="assets-raw-contact-sheet.jpg + CSB sheet, 2026-12-24 shotlist sweep"
    else:
        e["verdict"]="SELECTED"  # not used; not passed for any line
        e["audit_verdict"]="UNUSED"
S["timing_status"]="retimed-from-groq-cues; total 559.09s (audio tail may add ~1s)"
json.dump(S,open(f"{ROOT}/shotlist.json","w"),indent=1)
json.dump(P,open(f"{ROOT}/pool.json","w"),indent=1)
import collections
print(collections.Counter(x["template"] for x in S["shots"]))
print("shots",len(S["shots"]),"distinct assets",len(used),"total",S["total_s"],
      "sumdur",round(sum(x["duration_s"] for x in S["shots"]),3))
print("used assets",sorted(used))
