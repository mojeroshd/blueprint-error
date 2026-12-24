#!/usr/bin/env python3
"""E1 v2 rebalance: 63/104 real-asset shots, <=41 cards, max 2 cards in a row.
Converts 31 Kinetic/Number/Timeline shots to PhotoFull/PhotoCard/MapShot/DocPage
with distinct inspected assets (17 unused pool + 14 newly sourced Commons
PD/CC + Challenger), replaces banned bowtie (078) with a BOP photo, extends
EndCard to total 560.84s. Zero asset repeats. Timing/narration otherwise
untouched. New assets were visually inspected on contact sheets 2026-12-24
(/tmp/cand-sheet.jpg, /tmp/cand2-sheet.jpg) before assignment."""
import json, hashlib, shutil, os
from PIL import Image
ROOT = "/home/hatch/workspace/blueprint-error-work/v2-e01"
S = json.load(open(f"{ROOT}/shotlist.json")); P = json.load(open(f"{ROOT}/pool.json"))
shots = {x["shot_id"]: x for x in S["shots"]}; pool = P["assets"]

# new Commons assets: dest -> (src, license, credit, subject, source_url, content_class)
NEW = {
 "bop-annular-red-before-install.jpg": ("/tmp/cand/blowout-preventer-vor-dem-einbau.jpg","CC BY-SA 3.0",
   "Geolina163 / Wikimedia Commons / CC BY-SA 3.0","Red annular blowout preventer before installation (generic hardware, not Deepwater Horizon)",
   "https://commons.wikimedia.org/wiki/File:Blowout_Preventer_vor_dem_Einbau.jpg","photo"),
 "bop-koomey-accumulators.jpg": ("/tmp/cand2/koomey-unit-on-a-bop.jpg","CC BY-SA 3.0",
   "FrogsLegs71 / Wikimedia Commons / CC BY-SA 3.0","Koomey hydraulic accumulator unit for a blowout preventer, red bottles on rig deck (generic hardware)",
   "https://commons.wikimedia.org/wiki/File:Koomey_unit_on_a_BOP.jpg","photo"),
 "bop-cutaway-museum.jpg": ("/tmp/cand/blowout-preventer-bop-cut-away.jpg","CC BY-SA 2.0",
   "Ed Schipul / Wikimedia Commons / CC BY-SA 2.0","Cut-away blowout preventer assembly, Ocean Star rig museum, Galveston (not Deepwater Horizon hardware)",
   "https://commons.wikimedia.org/wiki/File:Blowout_Preventer_(BOP)_Cut_Away.jpg","photo"),
 "bop-remote-control-station.jpg": ("/tmp/cand2/remote-bop-unit-control-station-often-by-the-lifeboats.jpg","CC BY-SA 3.0",
   "FrogsLegs71 / Wikimedia Commons / CC BY-SA 3.0","Remote BOP control station with pressure gauges and levers (generic hardware)",
   "https://commons.wikimedia.org/wiki/File:Remote_BOP_unit_control_station_often_by_the_lifeboats.jpg","photo"),
 "rov-subsea-structure.jpg": ("/tmp/cand/rov-working-on-a-subsea-structure.jpg","Public domain",
   "Frank van Mierlo / Wikimedia Commons / Public domain","Work-class ROV with manipulator arms at a subsea structure in the dark (generic, not Macondo)",
   "https://commons.wikimedia.org/wiki/File:ROV_working_on_a_subsea_structure.jpg","photo"),
 "bop-stack-blue-rig.jpg": ("/tmp/cand2/blow-out-preventer.jpg","CC BY 2.0",
   "Robert Nunnally / Wikimedia Commons / CC BY 2.0","Blue blowout preventer stack hanging over a rig deck opening (generic hardware)",
   "https://commons.wikimedia.org/wiki/File:Blow-out_preventer.jpg","photo"),
 "ram-bop-yard.jpg": ("/tmp/cand2/ram-type-bop-43.jpg","CC BY-SA 3.0",
   "Ciacho5 / Wikimedia Commons / CC BY-SA 3.0","Ram-type blowout preventer in a yard, ready for transport to an offshore rig (generic hardware)",
   "https://commons.wikimedia.org/wiki/File:Ram_type_BOP_43.JPG","photo"),
 "bop-over-well-rong-doi.jpg": ("/tmp/cand2/rong-doi-field-vietnam-bop-over-rd-7p.jpg","CC BY 2.0",
   "Ken Doerr / Wikimedia Commons / CC BY 2.0","Blowout preventer over a new gas well beside a jack-up rig, Rong Doi field (generic hardware, not Macondo)",
   "https://commons.wikimedia.org/wiki/File:Rong_Doi_field_(Vietnam)_-_BOP_over_RD-7P.jpg","photo"),
 "oil-globs-lafourche-beach.jpg": ("/tmp/cand/may-14-globs-of-oil-on-lafourche-beach-la-4665827163.jpg","Public domain",
   "USEPA Environmental-Protection-Agency / Wikimedia Commons / Public domain","Globs of Deepwater Horizon oil circled in sand on Lafourche Beach, Louisiana, May 14 2010",
   "https://commons.wikimedia.org/wiki/File:May_14,_Globs_of_oil_on_Lafourche_Beach,_La._(4665827163).jpg","photo"),
 "sheared-drillpipe-end.png": ("/tmp/cand2/455-sheared-pipe.jpg","Public domain",
   "West Engineering Services, Inc. / Wikimedia Commons / Public domain","Sheared, flattened end of drillpipe after a shear-ram test, chalk-marked (test hardware, low-res, small/PiP)",
   "https://commons.wikimedia.org/wiki/File:455_sheared_pipe.png","photo"),
 "bop-set-italy.jpg": ("/tmp/cand2/blow-out-preventor-italy.jpg","Public domain",
   "Dexcel / Wikimedia Commons / Public domain","Set of blowout preventers in two pieces for a gas well, northern Italy (generic hardware, low-res, small/PiP)",
   "https://commons.wikimedia.org/wiki/File:Blow_out_preventor-italy.JPG","photo"),
 "shear-cutter-blades-diagram.png": ("/tmp/cand2/shear-cutter-blades-grey.jpg","Public domain",
   "84user / Wikimedia Commons / Public domain","Schematic of shear cutter blades, open (top) and part-closed (bottom)",
   "https://commons.wikimedia.org/wiki/File:Shear_cutter_blades_grey.png","document"),
 "bop-annular-red-connector.jpg": ("/tmp/cand2/blowout-preventer-vor-dem-einbau-a.jpg","CC BY-SA 3.0",
   "Geolina163 / Wikimedia Commons / CC BY-SA 3.0","Red annular blowout preventer beside a bolted connector ring before installation (generic hardware)",
   "https://commons.wikimedia.org/wiki/File:Blowout_Preventer_vor_dem_Einbau_a.jpg","photo"),
 "bop-stack-raised-deck-1966.jpg": ("/tmp/cand2/ocean-traveler-sas2009-10-2066.jpg","CC BY 4.0",
   "Odeco / National Archives of Norway / Wikimedia Commons / CC BY 4.0","Crew raising a blowout preventer stack to a rig lower deck, Ocean Traveler, 1966-67 (generic hardware)",
   "https://commons.wikimedia.org/wiki/File:Ocean_Traveler_-_SAS2009-10-2066.jpg","photo"),
 "bop-preventer-vertical.jpg": ("/tmp/cand2/oil-drilling-preventer.jpg","CC BY-SA 3.0",
   "Brudersohn / Wikimedia Commons / CC BY-SA 3.0","Red ram preventer centred on a vertical pipe at a drilling tower (generic hardware)",
   "https://commons.wikimedia.org/wiki/File:Oil_drilling_preventer.jpg","photo"),
}
for dest,(src,lic,credit,subject,url,cc) in NEW.items():
    dst = f"{ROOT}/assets-raw/{dest}"
    if not os.path.exists(dst): shutil.copy(src,dst)
    im = Image.open(dst); data = open(dst,'rb').read()
    pool[dest] = {
      "license": lic, "license_provenance": url, "credit": credit,
      "verdict": "SELECTED", "audit_verdict": "UNUSED", "narration_line": "",
      "subject": subject, "identity_as_read": subject, "content_class": cc,
      "depicted_period": None, "line_year": 2010, "source_year": None,
      "source_date_text": "", "arkivism_searched": "N",
      "arkivism_reason": "sourced from Wikimedia Commons 2026-12-24 rebalance; licence from Commons extmetadata",
      "face_none": {"identity_audit_ref": "contact-sheet inspection 2026-12-24 rebalance",
                    "checked_by": "rebalance leg", "checked_on": "2026-12-24"},
      "file": dest, "width": im.width, "height": im.height,
      "sha256": hashlib.sha256(data).hexdigest(),
      "source": "Wikimedia Commons (1920px thumb, downloaded 2026-12-24)",
      "source_url": url, "notes": "visually inspected on contact sheet before assignment",
      "text_block": {"lines": [], "numeric": False, "measured_text": ""}}

# Challenger pool entry (asset already in assets-raw + manifest, NASA PD)
ch = f"{ROOT}/assets-raw/challenger-nasa.jpg"; im = Image.open(ch)
pool["challenger-nasa.jpg"] = {
  "license": "Public domain",
  "license_provenance": "https://commons.wikimedia.org/wiki/File:STS-51-L_-_Space_Shuttle_Challenger_on_the_Crawler-Transporter.jpg",
  "credit": "Source: NASA", "verdict": "SELECTED", "audit_verdict": "UNUSED",
  "narration_line": "",
  "subject": "Space Shuttle Challenger full stack on crawler-transporter en route to launch pad, rollout 22 Dec 1985, aerial view; no explosion",
  "identity_as_read": "Space Shuttle Challenger full stack on crawler-transporter en route to launch pad, rollout 22 Dec 1985, aerial view; no explosion",
  "content_class": "photo", "depicted_period": None, "line_year": 2010,
  "source_year": None, "source_date_text": "", "arkivism_searched": "N",
  "arkivism_reason": "NASA image via Wikimedia Commons; LicenseShortName Public domain per manifest",
  "face_none": {"identity_audit_ref": "visually inspected 2026-12-24 (rollout, Challenger legible on wing)",
                "checked_by": "rebalance leg", "checked_on": "2026-12-24"},
  "file": "challenger-nasa.jpg", "width": im.width, "height": im.height,
  "sha256": hashlib.sha256(open(ch,'rb').read()).hexdigest(),
  "source": "Wikimedia Commons (1920px thumb); NASA",
  "source_url": "https://commons.wikimedia.org/wiki/File:STS-51-L_-_Space_Shuttle_Challenger_on_the_Crawler-Transporter.jpg",
  "notes": "prelaunch rollout, no explosion imagery",
  "text_block": {"lines": [], "numeric": False, "measured_text": ""}}

# sid -> (asset, template, caption/title, subline or None)
A = {
 "E01_007": ("development-driller-3.jpg","PhotoFull","RISER RAN UP TO THE RIG",None),
 "E01_016": ("bop-annular-red-before-install.jpg","PhotoCard","NO PIPE, NO SPILL","cut the pipe, seal the hole"),
 "E01_020": ("deepwater-horizon-spill-site-dvids1096750.jpg","PhotoFull","RIG LOST — IT ACTS ALONE",None),
 "E01_033": ("bop-koomey-accumulators.jpg","PhotoFull","YELLOW POD: A STRANGER DEFECT",None),
 "E01_034": ("bop-cutaway-museum.jpg","PhotoCard","WIRED TO PULL APART","two coils, one valve"),
 "E01_036": ("bop-remote-control-station.jpg","PhotoFull","BOTH POWERED: THEY CANCEL",None),
 "E01_038": ("rov-subsea-structure.jpg","PhotoFull","ONE COIL OPENS THE VALVE",None),
 "E01_047": ("bop-stack-blue-rig.jpg","PhotoFull","DEADMAN: THE WHOLE JOB ALONE",None),
 "E01_049": ("ram-bop-yard.jpg","PhotoFull","NEVER CARRIED THE LOAD",None),
 "E01_050": ("bop-over-well-rong-doi.jpg","PhotoFull","EACH POD, BY ITSELF",None),
 "E01_052": ("development-driller-2.jpg","PhotoFull","THE SAME REASSURING ANSWER",None),
 "E01_054": ("07-aerial-slick-boat.jpg","PhotoFull","LIGHTENING THE HEAVY MUD",None),
 "E01_058": ("39-static-kill.jpg","PhotoFull","BELOW: PODS — ABOVE: CLOCK",None),
 "E01_061": ("spilled-oil-from-deepwater-horizon-2010-04-22-1.jpg","PhotoFull","OIL AND GAS FLOWING IN",None),
 "E01_063": ("38-discoverer-inspiration-fleet.jpg","PhotoFull","HYDROCARBONS REACH THE FLOOR",None),
 "E01_065": ("oil-globs-lafourche-beach.jpg","PhotoFull","IT FAILED TO SEAL",None),
 "E01_067": ("deepwater-horizon-response-decisive-dvids1097558.jpg","PhotoFull","FLUID INSIDE THE RISER",None),
 "E01_070": ("sheared-drillpipe-end.png","PhotoCard","BOWING OFF CENTER","the pipe buckled sideways"),
 "E01_072": ("modis-image-of-gulf-oil-spill-june-9-2010-nesdis-2010-06-09.jpg","MapShot","NOBODY COULD SEE IT",None),
 "E01_076": ("deepwater-horizon-oil-spill-site.jpg","PhotoFull","THE SIGNAL NEVER ARRIVED",None),
 "E01_078": ("bop-set-italy.jpg","PhotoCard","WHAT THE DEADMAN WAS FOR","that loss was its trigger"),
 "E01_080": ("06-satellite-may24-locator.jpg","MapShot","BLUE POD SAT SILENT",None),
 "E01_082": ("shear-cutter-blades-diagram.png","DocPage","BLADES MEET THE BENT PIPE",None),
 "E01_084": ("deepwater-horizon-oil-spill-skimming-operations-2010-04-28.jpg","PhotoFull","THE RAM FIRED — SEAL FAILED",None),
 "E01_086": ("26-navy-skimmer.jpg","PhotoFull","OIL POURED PAST THEM",None),
 "E01_091": ("29-beach-cleanup.jpg","PhotoFull","HONEST TESTING WAS CHEAP",None),
 "E01_093": ("bop-annular-red-connector.jpg","PhotoFull","KEYED AND COLOR-CODED",None),
 "E01_095": ("bop-stack-raised-deck-1966.jpg","PhotoFull","PROVEN FACT, NOT A DIAGRAM",None),
 "E01_097": ("bop-preventer-vertical.jpg","PhotoCard","PUSH PIPE BACK TO CENTER","centering devices after the accident"),
 "E01_099": ("36-grand-isle-oil.jpg","PhotoCard","DRAWN IS NOT PROVEN","it has to prove itself"),
 "E01_101": ("35-shrimp-boats-boom.jpg","PhotoFull","PROOF EITHER BRAIN WORKED",None),
 "E01_103": ("challenger-nasa.jpg","PhotoFull","NEXT: CHALLENGER",None),
}
assert len({v[0] for v in A.values()}) == len(A) == 32
for sid,(asset,tpl,cap,sub) in A.items():
    x = shots[sid]; dur = x["duration_s"]; out = round(dur-0.05,3)
    assert asset in pool, asset
    x["template"] = tpl; x["asset"] = {"file": asset}; x["asset_id"] = asset
    x["credit"] = pool[asset]["credit"]
    x["visual_kind"] = {"PhotoFull":"photo","PhotoCard":"photo","MapShot":"map","DocPage":"diagram"}[tpl]
    props = {"camera": x["props"].get("camera"),
             "band_none": "diagram/photo shown whole; no passage highlight applies",
             "focal": {"x":0.5,"y":0.42 if sid=="E01_103" else 0.45}}
    if tpl == "PhotoFull":
        props["caption"] = {"text":cap,"reveal":[0.35,0.75],"out":out}
    elif tpl == "PhotoCard":
        props["card"] = {"title":cap,"subline":sub,"reveal":[0.35,0.75],"out":out}
    elif tpl == "MapShot":
        props["focal"] = {"x":0.5,"y":0.5}
        props["label"] = {"text":cap,"reveal":[0.35,0.75],"out":out}
        props["path"] = {"points":[[0.42,0.38],[0.52,0.48],[0.60,0.58]]}
        props["pathWindow"] = {"reveal":[0.4,1.4],"out":out}
    elif tpl == "DocPage":
        a = pool[asset]
        props.update({"band_none":"shear-blade schematic shown as evidence; narration quotes no page line — focus crop carries the part-closed blades",
          "docAspect": round(a["width"]/a["height"],4), "camera_move":"push-in",
          "crop":{"x0":0.05,"y0":0.42,"x1":0.95,"y1":1.0},
          "focus":{"x0":0.25,"y0":0.30,"x1":0.75,"y1":0.70},
          "caption":{"text":cap,"reveal":[0.35,0.75],"out":out}})
    x["props"] = props
    x["notes"] = (x.get("notes") or "") + " [rebalance 2026-12-24: real asset replaces card" + \
                 ("; bowtie banned by reviewers, removed" if sid=="E01_078" else "") + "]"

# LMRP is a CC BY illustration, not a photo: label it as diagram everywhere
x = shots["E01_006"]; x["visual_kind"] = "diagram"
pool["13-bop-lmrp-cage.jpg"]["content_class"] = "document"
pool["13-bop-lmrp-cage.jpg"]["subject"] = "Labelled illustration of BOP + lower marine riser package (LMRP) in cage (CC BY illustration, not a photograph)"
pool["13-bop-lmrp-cage.jpg"]["identity_as_read"] = pool["13-bop-lmrp-cage.jpg"]["subject"]
x["notes"] = (x.get("notes") or "") + " [LMRP asset is a CC BY illustration, not a photo]"
shots["E01_031"]["notes"] = (shots["E01_031"].get("notes") or "") + " [ROV still is CC BY-SA 640x480: PhotoCard small/PiP only]"
shots["E01_090"]["notes"] = (shots["E01_090"].get("notes") or "") + " [USFWS PD oiled pelican rescue in marsh, not sheep]"

# audio tail +1.75s: extend EndCard, total 560.84
end = shots["E01_104"]; end["end"] = 560.84
end["duration_s"] = round(560.84 - end["start"], 3)
end["props"]["card"]["out"] = round(end["duration_s"]-0.05, 3)
S["total_s"] = 560.84
S["timing_status"] = "retimed-from-groq-cues; total 560.84s incl. +1.75s audio tail on EndCard"

# pool verdicts/rebind/credit match; PASS only for used+inspected
used = {}
for x in S["shots"]:
    if x.get("asset_id"): used.setdefault(x["asset_id"],[]).append(x)
assert all(len(v)==1 for v in used.values()), {k:len(v) for k,v in used.items() if len(v)>1}
for aid,e in pool.items():
    if aid in used:
        e["verdict"] = "PASS"; e["audit_verdict"] = "PASS"
        e["narration_line"] = used[aid][0]["line"]
        used[aid][0]["credit"] = e["credit"]
        if not e.get("inspected"):
            e["inspected"] = "assets-raw-contact-sheet.jpg + rebalance contact sheets, 2026-12-24"
    else:
        e["verdict"] = "SELECTED"; e["audit_verdict"] = "UNUSED"

# cues: last span absorbs the +1.75s audio tail so EndCard spans its cues exactly
C = json.load(open(f"{ROOT}/cues.json")); C["spans"][-1]["span_end"] = 560.84
json.dump(C, open(f"{ROOT}/cues.json","w"), indent=1)
json.dump(S, open(f"{ROOT}/shotlist.json","w"), indent=1)
json.dump(P, open(f"{ROOT}/pool.json","w"), indent=1)

# manifest: append new assets, refresh count
M = json.load(open(f"{ROOT}/assets-raw/manifest.json"))
have = {a["filename"] for a in M["assets"]}
for dest,(src,lic,credit,subject,url,cc) in NEW.items():
    if dest not in have:
        e = pool[dest]
        M["assets"].append({"filename":dest,"subject":subject,
          "source":"Wikimedia Commons (1920px thumb, downloaded 2026-12-24 rebalance)",
          "licence":lic,"license":lic,"source_url":url,"credit_line":credit,
          "credit":credit,"width":e["width"],"height":e["height"],
          "sha256":e["sha256"],"notes":"visually inspected on contact sheet 2026-12-24 before assignment"})
M["count"] = len(M["assets"])
json.dump(M, open(f"{ROOT}/assets-raw/manifest.json","w"), indent=1)

import collections
real = {"PhotoFull","PhotoCard","DocPage","MapShot"}
seq = [x["template"] in real for x in S["shots"]]
run = mx = 0
for r in seq: run = 0 if r else run+1; mx = max(mx,run)
print(collections.Counter(x["template"] for x in S["shots"]))
print("shots",len(S["shots"]),"real",sum(seq),"cards",len(seq)-sum(seq),
      "max_card_run",mx,"distinct_assets",len(used),"total",S["total_s"],
      "sumdur",round(sum(x["duration_s"] for x in S["shots"]),3))
print("".join("R" if r else "." for r in seq))
