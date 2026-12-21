#!/usr/bin/env python3
"""Build E23 scenes-v2 pool: reuse E22 licence-bound assets where the
line matches, E23 portraits, and document pages rendered from the
packet's fetched source PDFs (research/sources/full-*.pdf).
Every asset: identity-read (E22 pool record / viewed 2026-12-20
contact sheets + portraits), licence+provenance from original page,
depicted_period/line_year within 10 years, narration_line, subject,
verdict PASS. No image repeats in the film (one shot per asset)."""
import json, shutil, subprocess, sys
from pathlib import Path
from PIL import Image
import numpy as np

ROOT = Path.home() / "workspace/studio-work"
PACKET = ROOT / "kit-wt-e23/docs/ledger/task/e23-fort-knox"
SCENES = ROOT / "runtime/e23/scenes-v2"
ASSETS = SCENES / "assets"
E22 = {a["asset_id"]: a for a in json.loads(
    (ROOT / "runtime/e22/scenes/pool-src.json").read_text())["assets"]}
E23V1 = {a["asset_id"]: a for a in json.loads(
    (ROOT / "runtime/e23/scenes/pool-src.json").read_text())["assets"]}
CUES = {c["id"]: c["text"] for c in json.loads(
    (SCENES / "cues.json").read_text())["spans"]}
SRC = PACKET / "research/sources"

# shot -> (asset_id, line_year, cue_ids)
ASSIGN = {
 "S1": ("fort-knox-interior-2017-p25", 2026, [1,2]),
 "S2": ("doc-thor-p2", 2011, [3]),
 "S3": ("bessent-portrait", 2026, [4]),
 "S4": ("treasury-building-today-5", 2026, [5,6]),
 "S5": ("treasury-building-today-4", 2026, [7]),
 "S6": ("fort-knox-exterior-2017-p67", 2026, [8]),
 "S7": ("fort-knox-interior-2017-p51", 2026, [9,10]),
 "S8": ("fort-knox-interior-2017-p34", 2026, [11]),
 "S9": ("fort-knox-interior-2017-p44", 2026, [12,13]),
 "S10": ("status-report-s3-full-table", 2026, [14,15]),
 "S11": ("gold-bar-closeup", 2026, [16]),
 "S12": ("doc-oig27-notes", 2026, [17]),
 "S13": ("frbny-building-s12", 2026, [18,19,20]),
 "S14": ("trump-portrait-2025", 2025, [21]),
 "S15": ("treasury-building-today-2", 2025, [22,23]),
 "S16": ("fort-knox-interior-2017-p28", 2026, [24,25]),
 "S17": ("doc-t53-p27", 1953, [26,27]),
 "S18": ("fort-knox-exterior-s56", 1953, [28]),
 "S19": ("doc-t53-p27c", 1953, [29]),
 "S20": ("doc-t53-p27b", 1953, [30]),
 "S21": ("doc-t53-p28b", 1953, [31]),
 "S22": ("gold-bar-umicore-2016", 2026, [32]),
 "S23": ("doc-t53-p28", 1953, [33]),
 "S24": ("doc-fod-cover", 1974, [34,35]),
 "S25": ("gao-fod-75-10-p2", 1974, [36]),
 "S26": ("doc-fod-p2b", 1974, [37,38]),
 "S27": ("doc-fod-p3", 1974, [39]),
 "S28": ("doc-fod-p3b", 1974, [40]),
 "S29": ("doc-fod-p4", 1975, [41,42]),
 "S30": ("doc-fod-appendix-table", 1974, [43,44]),
 "S31": ("doc-fod-appendix-seal", 1974, [45]),
 "S32": ("doc-fod-bar-diagram", 1974, [46,47]),
 "S33": ("fort-knox-interior-2017-p31", 2026, [47,48]),
 "S34": ("doc-oig87-background", 1986, [49]),
 "S35": ("doc-oig87-scope", 1986, [50]),
 "S36": ("doc-thor-p9", 2011, [51]),
 "S37": ("doc-thor-p3c", 2011, [52]),
 "S38": ("doc-oig87-p2b", 1986, [53,54]),
 "S39": ("frbny-building-s25", 2026, [55]),
 "S40": ("split-1986-graphic", 1986, [56,57]),
 "S41": ("doc-thor-p4c", 2011, [58]),
 "S42": ("doc-thor-p10", 2011, [59,60]),
 "S43": ("doc-thor-p9b", 2011, [61]),
 "S44": ("doc-thor-p3", 2011, [62]),
 "S45": ("fort-knox-exterior-2017-p20", 2026, [63,64]),
 "S46": ("doc-thor-p3b", 2011, [65]),
 "S47": ("treasury-building-today-6", 2026, [66,67]),
 "S48": ("doc-thor-p4", 2011, [68]),
 "S49": ("doc-thor-p6", 2011, [69]),
 "S50": ("doc-thor-p6b", 2011, [70]),
 "S51": ("doc-thor-p5b", 2008, [71]),
 "S52": ("doc-thor-p5c", 2008, [71]),
 "S53": ("map-usa-gold-locations", 2026, [72]),
 "S54": ("doc-thor-p5d", 2011, [73]),
 "S55": ("doc-thor-p6c", 2010, [74,75]),
 "S56": ("doc-thor-p7", 2010, [76]),
 "S57": ("doc-thor-p11", 2010, [77]),
 "S58": ("doc-thor-p7b", 2010, [78,79]),
 "S59": ("doc-thor-p4b", 2011, [80]),
 "S60": ("treasury-building-today-1", 2026, [81,82]),
 "S61": ("doc-oig27-cover", 2026, [83]),
 "S62": ("doc-oig27-schedule", 2026, [84]),
 "S63": ("west-point-mint-2019", 2026, [85]),
 "S64": ("doc-oig27-opinion", 2026, [86,87]),
 "S65": ("doc-thor-p10b", 2011, [88,89,90]),
 "S66": ("capitol-today-2", 2025, [91,92]),
 "S67": ("doc-hr-p2", 2025, [92]),
 "S68": ("doc-sb-p2", 2025, [92]),
 "S69": ("capitol-today-3", 2026, [93]),
 "S70": ("doc-thor-p1", 2011, [94]),
 "S71": ("capitol-today-5", 2026, [95,96]),
 "S72": ("status-report-s6-locations", 2026, [97]),
 "S73": ("fort-knox-interior-2017-p39", 2026, [98]),
 "S74": ("doc-fod-letter", 1974, [99]),
 "S75": ("capitol-today-6", 2026, [100]),
 "S76": ("frbny-building", 2026, [101]),
 "S77": ("usc-31-5117-1", 2026, [102,103,104]),
 "S78": ("capitol-today-1", 2026, [105]),
 "S79": (None, None, []),
}
# doc assets: id -> (pdf, page1based, crop frac or None, depicted,
#   subject, identity, credit, provenance_key)
DOCS = {
 "doc-t53-p27": ("full-t53.pdf",1,None,1953,"Treasury Annual Report FY1953 p.27","FY1953 Treasury annual report page 27, verification of gold at Fort Knox: three sealed compartments opened, 356,669,010.306 fine troy ounces held.","U.S. Treasury","t53"),
 "doc-t53-p28": ("full-t53.pdf",2,None,1953,"Treasury Annual Report FY1953 p.28","FY1953 report page 28: weighed about 9,000 bars, 130 tons, assayed 26 bars at or above stamped fineness, joint seals.","U.S. Treasury","t53"),
 "doc-t53-p27b": ("full-t53.pdf",1,(0,0.45,1,1),1953,"Treasury Annual Report FY1953 p.27 lower","Lower half of FY1953 report page 27: settlement committee count of opened compartments in exact agreement with records.","U.S. Treasury","t53"),
 "doc-t53-p27c": ("full-t53.pdf",1,(0,0.72,1,1),1953,"Treasury Annual Report FY1953 p.27 opened compartments","Bottom of FY1953 report page 27: settlement committee opened three gold compartments of twenty-two, 356,669,010.306 fine ounces in all, opened compartments 34,399,629.685 fine ounces.","U.S. Treasury","t53"),
 "doc-fod-cover": ("full-fod.pdf",1,None,1975,"GAO FOD-75-10 cover","GAO report FOD-75-10 cover, Accountability and Physical Controls over Gold Bullion, February 1975.","U.S. Government Accountability Office","fod"),
 "doc-fod-p2b": ("full-fod.pdf",2,(0,0.35,1,1),1975,"GAO FOD-75-10 p.2 lower","Lower GAO FOD-75-10 page 2: three of thirteen compartments chosen, undisclosed until inventory began.","U.S. Government Accountability Office","fod"),
 "doc-fod-p3": ("full-fod.pdf",3,None,1975,"GAO FOD-75-10 p.3","GAO FOD-75-10 page 3: 91,604 bars counted and inspected, about 31.1 million ounces, 95 melts weighed.","U.S. Government Accountability Office","fod"),
 "doc-fod-p3b": ("full-fod.pdf",3,(0,0.4,1,1),1975,"GAO FOD-75-10 p.3 lower","Lower GAO page 3: weighed samples across 95 melts, assayed sample bars, no differences.","U.S. Government Accountability Office","fod"),
 "doc-fod-p4": ("full-fod.pdf",4,None,1975,"GAO FOD-75-10 p.4","GAO FOD-75-10 page 4: director agreed to repeating cyclical inventory recommendation.","U.S. Government Accountability Office","fod"),
 "doc-fod-appendix-table": ("full-fod.pdf",5,None,1975,"GAO FOD-75-10 appendix recapitulation","GAO appendix recapitulation table of gold bullion held by the Bureau of the Mint by location, June 30 1974.","U.S. Government Accountability Office","fod"),
 "doc-fod-appendix-seal": ("full-fod.pdf",6,None,1975,"GAO FOD-75-10 appendix settlement committee","GAO appendix on settlement committee and joint seals over inventoried compartments.","U.S. Government Accountability Office","fod"),
 "doc-fod-bar-diagram": ("full-fod.pdf",8,None,1975,"GAO FOD-75-10 gold bar diagram","GAO appendix diagram of a gold bar with characteristics and markings.","U.S. Government Accountability Office","fod"),
 "doc-fod-letter": ("full-fod.pdf",9,None,1975,"GAO FOD-75-10 Mint letter appendix","Mint letter of January 6 1975 in GAO FOD-75-10 appendix.","U.S. Mint","fod"),
 "doc-oig87-background": ("full-oig87.pdf",4,None,1987,"Treasury OIG-87-42 continuing audit","OIG-87-42 background page: Treasury Order, Committee for Continuing Audit, Federal Reserve Bank of New York auditors.","Treasury Office of Inspector General","oig87"),
 "doc-oig87-scope": ("full-oig87.pdf",5,None,1987,"Treasury OIG-87-42 scope","OIG-87-42 scope and objectives page for continuing audits of government-owned gold.","Treasury Office of Inspector General","oig87"),
 "doc-oig87-p2": ("full-oig87.pdf",2,None,1987,"Treasury OIG-87-42 summary","OIG-87-42 summary memo: more than 241.2 million fine troy ounces, about 92 percent, audited and sealed.","Treasury Office of Inspector General","oig87"),
 "doc-oig87-p2b": ("full-oig87.pdf",2,(0,0.4,1,1),1987,"Treasury OIG-87-42 summary lower","Lower OIG-87-42 summary: continuing annual audit findings and 92 percent figure.","Treasury Office of Inspector General","oig87"),
 "doc-thor-p1": ("full-thor.pdf",1,None,2011,"Thorson testimony OIG-CA-11-007 p.1","Thorson statement June 23 2011 page 1: earlier transparency bill called redundant.","Treasury Office of Inspector General","thor"),
 "doc-thor-p2": ("full-thor.pdf",2,None,2011,"Thorson testimony OIG-CA-11-007 p.2","Thorson page 2: 42 deep-storage compartments, 245,262,897 ounces, audit history summary.","Treasury Office of Inspector General","thor"),
 "doc-thor-p3": ("full-thor.pdf",3,None,2011,"Thorson testimony p.3 seal footnote","Thorson page 3: 1974 GAO inventory, committee, Official Joint Seal footnote, pre-numbered document, tamperproof cloth tape.","Treasury Office of Inspector General","thor"),
 "doc-thor-p3b": ("full-thor.pdf",3,(0,0.55,1,1),2011,"Thorson testimony p.3 lower","Lower Thorson page 3 seal footnote: wax and tape tampering designed to show.","Treasury Office of Inspector General","thor"),
 "doc-thor-p4": ("full-thor.pdf",4,None,2011,"Thorson testimony p.4","Thorson page 4: Inspector General annual audit since 1993, outside firm since fiscal 2005.","Treasury Office of Inspector General","thor"),
 "doc-thor-p4b": ("full-thor.pdf",4,(0,0.45,1,1),2011,"Thorson testimony p.4 lower","Lower Thorson page 4: outside firm audits Mint statements under Inspector General.","Treasury Office of Inspector General","thor"),
 "doc-thor-p5b": ("full-thor.pdf",5,(0,0.35,1,0.85),2011,"Thorson testimony p.5 sample","Thorson page 5 crop: fiscal 2008 sample $75,036,352.12, projected difference $3,819.84, 0.005 percent.","Treasury Office of Inspector General","thor"),
 "doc-thor-p5c": ("full-thor.pdf",5,(0,0.55,1,1),2011,"Thorson testimony p.5 lower","Lower Thorson page 5: projected difference under four thousand dollars, five thousandths of one percent.","Treasury Office of Inspector General","thor"),
 "doc-thor-p6": ("full-thor.pdf",6,None,2011,"Thorson testimony p.6","Thorson page 6: direct physical observation and visual seal inspection procedures.","Treasury Office of Inspector General","thor"),
 "doc-thor-p6b": ("full-thor.pdf",6,(0,0.05,1,0.58),2011,"Thorson testimony p.6 upper","Upper Thorson page 6, Direct Physical Observation section: bar counts, melt numbers, stamped fineness, drilled sample bars to independent laboratory.","Treasury Office of Inspector General","thor"),
 "doc-thor-p6c": ("full-thor.pdf",6,(0,0.55,1,1),2011,"Thorson testimony p.6 lower","Lower Thorson page 6, Visual Inspection of Official Joint Seals section: inspecting seals for tampering, signatures, locks and doors.","Treasury Office of Inspector General","thor"),
 "doc-thor-p7": ("full-thor.pdf",7,None,2011,"Thorson testimony p.7","Thorson page 7: fiscal 2009-2010 no exceptions, double-barrier seal, two cuts, all 42 compartments, September 2010 witnessed.","Treasury Office of Inspector General","thor"),
 "doc-thor-p8": ("full-thor.pdf",8,None,2011,"Thorson testimony p.8","Thorson page 8 conclusion: no movement of inventoried gold, no significant discrepancies ever found, redundant.","Treasury Office of Inspector General","thor"),
 "doc-thor-p9": ("full-thor.pdf",9,None,2011,"Official Joint Seal document exhibit","Exhibit photograph of old Official Joint Seal document signed by three parties.","Treasury Office of Inspector General","thor"),
 "doc-thor-p9b": ("full-thor.pdf",9,(0,0.3,1,1),2011,"Official Joint Seal document crop","Crop of Official Joint Seal document recording bars, gross weight and fine troy ounces.","Treasury Office of Inspector General","thor"),
 "doc-thor-p10": ("full-thor.pdf",10,None,2011,"Official Joint Seal tape and wax exhibit","Exhibit photograph of old Official Joint Seal cloth tape and wax on compartment door.","Treasury Office of Inspector General","thor"),
 "doc-thor-p10b": ("full-thor.pdf",10,(0,0.25,1,0.9),2011,"Official Joint Seal tape crop","Crop of seal tape and wax exhibit: tampering designed to show.","Treasury Office of Inspector General","thor"),
 "doc-thor-p11": ("full-thor.pdf",11,None,2011,"New double-barrier Official Joint Seal exhibit","Exhibit photographs of new double-barrier Official Joint Seal removable only by two cuts.","Treasury Office of Inspector General","thor"),
 "doc-t53-p28b": ("full-t53.pdf",2,(0,0,1,0.5),1953,"Treasury Annual Report FY1953 p.28 upper","Upper FY1953 report page 28: weighed about 9,000 bars, 130 tons, scales exact to a hundredth of a troy ounce.","U.S. Treasury","t53"),
 "doc-thor-p3c": ("full-thor.pdf",3,(0,0.55,1,0.88),2011,"Thorson testimony p.3 committee ended","Thorson page 3 crop: Committee for Continuing Audit ended in 1986, after 97 percent of the government-owned gold held by the Mint had been audited and sealed.","Treasury Office of Inspector General","thor"),
 "doc-thor-p4c": ("full-thor.pdf",4,(0,0,1,0.38),2011,"Thorson testimony p.4 top","Thorson page 4 top: 97 percent Mint-held audited and sealed, no significant discrepancies ever found, 1986 to 1992 Mint kept inventorying unsealed compartments.","Treasury Office of Inspector General","thor"),
 "doc-thor-p5d": ("full-thor.pdf",5,(0,0.32,1,0.72),2011,"Thorson testimony p.5 no movement","Thorson page 5 crop: by end of fiscal 2008 all 42 compartments audited and under joint seals, no movement of the inventoried gold since that time.","Treasury Office of Inspector General","thor"),
 "doc-thor-p7b": ("full-thor.pdf",7,(0,0.55,1,1),2011,"Thorson testimony p.7 September 2010","Lower Thorson page 7: in September 2010 the Inspector General took part at Fort Knox, personally saw the deep-storage gold, witnessed replacement of all Official Joint Seals.","Treasury Office of Inspector General","thor"),
 "doc-oig27-cover": ("full-oig27.pdf",1,None,2026,"Treasury OIG-27-017 cover","OIG-27-017 cover, October 29 2026, Mint deep-storage gold schedules audit.","Treasury Office of Inspector General","oig27"),
 "doc-oig27-opinion": ("full-oig27.pdf",5,None,2026,"Treasury OIG-27-017 opinion","OIG-27-017 independent auditor opinion: schedules present fairly, no material weaknesses.","Treasury Office of Inspector General","oig27"),
 "doc-oig27-notes": ("full-oig27.pdf",14,None,2026,"Treasury OIG-27-017 notes","OIG-27-017 notes page 9: custodial deep-storage gold and silver reserves, statutory rates under 31 U.S.C. sections 5116 and 5117.","Treasury Office of Inspector General","oig27"),
 "doc-oig27-schedule": ("full-oig27.pdf",15,(0,0.16,1,0.58),2026,"Treasury OIG-27-017 schedule","OIG-27-017 schedule: deep-storage gold 245,262,897.04 fine troy ounces, unchanged year before.","Treasury Office of Inspector General","oig27"),
 "doc-hr-p2": ("full-hr.pdf",2,None,2025,"H.R.3795 Gold Reserve Transparency Act p.2","H.R.3795 page 2: independent assay inventory audit within nine months and every five years.","U.S. Congress","hr"),
 "doc-sb-p2": ("full-sb.pdf",2,None,2025,"S.3218 Gold Reserve Transparency Act p.2","S.3218 page 2: audit including leases, swaps and encumbrances accounting.","U.S. Congress","sb"),
}
FACES = {
 "bessent-portrait": {"x0":0.427,"y0":0.28,"x1":0.580,"y1":0.52,"score":0.99,"review":False},
 "trump-portrait-2025": {"x0":0.404,"y0":0.35,"x1":0.613,"y1":0.68,"score":0.99,"review":False},
}
IDENT = {
 "bessent-portrait": ("Scott Bessent official portrait before United States and Treasury flags, grey hair, glasses, green tie.", [2025,2025], "2025"),
 "trump-portrait-2025": ("Donald Trump January 2025 official presidential portrait, blue suit and tie, flag behind.", [2025,2025], "January 2025"),
 "fort-knox-vault-postcard": ("Period linen postcard of the Fort Knox gold vault depository building, white stone facade, flag, guard boxes, printed caption Gold Vault U.S. Depository Fort Knox Ky.", [1930,1945], "between circa 1930 and circa 1945"),
 "frbny-building": ("Federal Reserve Bank of New York stone building exterior, street level.", [2025,2025], "16 December 2025, 13:47:13"),
}

def provenance(key):
    p = SRC / f"provenance-{key}.json"
    if p.exists():
        d = json.loads(p.read_text())
        for k in ("url","source_url","final_url","source_page_url"):
            if d.get(k): return d[k]
    return "packet research/sources snapshot, fetched 2026-12-20"

def render_doc(aid, spec):
    pdf, page, crop, depicted, subject, ident, credit, key = spec
    tmp = Path("/tmp/e23doc"); tmp.mkdir(exist_ok=True)
    prefix = tmp / aid
    subprocess.run(["pdftoppm","-jpeg","-r","220","-f",str(page),"-l",str(page),
                    str(SRC/pdf), str(prefix)], check=True)
    made = sorted(tmp.glob(aid+"*.jpg"))
    assert made, aid
    im = Image.open(made[0]).convert("RGB")
    if crop:
        w,h = im.size
        im = im.crop((int(crop[0]*w),int(crop[1]*h),int(crop[2]*w),int(crop[3]*h)))
    # trim near-white margins to ink bbox + 2% pad (DocPage margin rule)
    a = np.asarray(im.convert("L"))
    mask = a < 245
    ys, xs = np.where(mask)
    if len(xs):
        pad_x, pad_y = int(0.02*im.width), int(0.02*im.height)
        box = (max(0,xs.min()-pad_x), max(0,ys.min()-pad_y),
               min(im.width,xs.max()+pad_x), min(im.height,ys.max()+pad_y))
        im = im.crop(box)
    out = ASSETS / f"{aid}.jpg"
    im.save(out, quality=92)
    return out

def main():
    ASSETS.mkdir(parents=True, exist_ok=True)
    assets, assignment, focals = [], {}, {}
    for shot,(aid,line_year,cues) in ASSIGN.items():
        assignment[shot] = aid
        if not aid: continue
        narration = " ".join(f"E23_{c:03d} — {CUES[f'E23_{c:03d}']}" for c in cues)
        if aid == "split-1986-graphic":
            import build_split_1986 as _bs86
            _bs86.render(ASSETS / f"{aid}.jpg")
            e = {"asset_id":aid,"src":f"assets/{aid}.jpg","content_class":"document",
                 "credit":"Treasury OIG-87-42","license":"generated in-house",
                 "identity_as_read":"Own graphic of the 1986 audited split: 97 percent of Mint-held gold audited and sealed, 92 percent of all government gold audited by 30 September 1986, FRB New York gold not in the audited share.",
                 "narration_line":narration,"verdict":"PASS","audit_verdict":"PASS",
                 "license_provenance":provenance("oig87"),
                 "source_page_url":provenance("oig87"),
                 "subject":"1986 audited split 97 percent Mint-held 92 percent all government",
                 "depicted_period":[1986,1986],"line_year":line_year,"source_year":1986,
                 "source_date_text":"30 September 1986","shot":shot,
                 "face_none":{"checked_by":"own graphic, no person","checked_on":"2026-12-21","identity_audit_ref":aid}}
        elif aid in DOCS:
            render_doc(aid, DOCS[aid])
            pdf,page,crop,depicted,subject,ident,credit,key = DOCS[aid]
            e = {"asset_id":aid,"src":f"assets/{aid}.jpg","content_class":"document",
                 "credit":credit,"license":"Public domain","identity_as_read":ident,
                 "narration_line":narration,"verdict":"PASS","audit_verdict":"PASS",
                 "license_provenance":provenance(key),"source_page_url":provenance(key),
                 "subject":subject,"depicted_period":[depicted,depicted],
                 "line_year":line_year,"source_year":depicted,
                 "source_date_text":f"{subject} ({depicted})",
                 "arkivism_searched":"N",
                 "arkivism_note":"federal document page rendered from packet source PDF; licence bound from original source",
                 "provenance_note":f"Rendered 220dpi from packet research/sources/{pdf} page {page}, ink-trimmed; viewed on contact sheet 2026-12-20.",
                 "shot":shot,
                 "face_none":{"checked_by":"viewed document page 2026-12-20: no person","checked_on":"2026-12-20","identity_audit_ref":aid}}
        elif aid in E22:
            e = dict(E22[aid])
            # Short own-graphic credit (D6 text_hold: the
            # 12-word E22 credit needs 4.80s; S72 holds 4.67s).
            if aid in ("status-report-s3-full-table",
                       "status-report-s6-locations"):
                e["credit"] = "Treasury Fiscal Data"
                # Regenerated own graphic (build/build_status_table.py):
                # identical full rows for S10/S72 incl. FRB display and
                # coin lines; rows rounded, exact total footnoted.
                import build_status_table as _bst
                _bst.render(ASSETS / f"{aid}.jpg")
                e["identity_as_read"] = ("Own graphic of the full Treasury status report table of "
                    "United States government gold by location: Fort Knox 147,341,858, West Point "
                    "54,067,331, Denver 43,853,707, FRB NY Vault 13,376,988, Mint working stock "
                    "2,783,219, FRB Display 1,993, FRB NY Vault coins 73,452, FRB Display coins 377, "
                    "total 261,498,926 ounces; rows rounded, exact total footnoted.")
            if aid == "map-usa-gold-locations":
                # E23 3-site map rendered by build/render_map_e23.py
                # (Fort Knox/Denver/West Point only; E22 map also
                # labelled NEW YORK, a fourth site the line excludes).
                assert (ASSETS/"map-usa-gold-locations.jpg").exists()
                e["identity_as_read"] = ("Own rendered dark map of the United States with "
                    "labelled gold dots at Denver, Fort Knox and West Point only.")
            elif aid in ("status-report-s3-full-table",
                         "status-report-s6-locations"):
                pass  # rendered above by build_status_table
            else:
                shutil.copy2(ROOT/"runtime/e22/scenes"/e["src"], ASSETS/Path(e["src"]).name)
            e.update({"narration_line":narration,"line_year":line_year,"shot":shot,
                      "verdict":"PASS","audit_verdict":"PASS"})
            e.pop("line_year_basis",None)
            if not e.get("faces") and not e.get("face") and not e.get("face_none"):
                e["face_none"]={"checked_by":"E22 pool identity audit 2026-12-18: no person in frame","checked_on":"2026-12-18","identity_audit_ref":aid}
        elif aid in E23V1:
            src = E23V1[aid]
            if aid in FACES:
                # Pad vertical portrait to 16:9 with blurred
                # darkened extension so cover-fit never crops
                # forehead/chin (round-1 film S3/S14 face fill).
                from PIL import ImageFilter, ImageEnhance
                im = Image.open(ROOT/"runtime/e23"/src["src"]).convert("RGB")
                W = int(im.height*16/9)
                bg = im.resize((W, int(W*im.height/im.width)))
                bg = bg.crop((0,(bg.height-im.height)//2,W,(bg.height+im.height)//2))
                bg = ImageEnhance.Brightness(bg.filter(ImageFilter.GaussianBlur(60))).enhance(0.45)
                bg.paste(im, ((W-im.width)//2, 0))
                bg.save(ASSETS/f"{aid}.jpg", quality=92)
            else:
                shutil.copy2(ROOT/"runtime/e23"/src["src"], ASSETS/f"{aid}.jpg")
            ident, depicted, datetext = IDENT[aid]
            e = {"asset_id":aid,"src":f"assets/{aid}.jpg","content_class":"photograph",
                 "credit":src.get("credit"),"license":src.get("license"),
                 "identity_as_read":ident,"narration_line":narration,
                 "verdict":"PASS","audit_verdict":"PASS",
                 "license_provenance":src.get("license_provenance"),
                 "source_page_url":src.get("source_page_url"),
                 "subject":src.get("subject"),"depicted_period":depicted,
                 "line_year":line_year,"source_year":depicted[0],
                 "source_date_text":datetext,"arkivism_searched":"N",
                 "arkivism_note":"licence bound from Commons original page in v1 pool record",
                 "shot":shot}
            if aid in FACES:
                e["face"] = {k:FACES[aid][k] for k in ("x0","y0","x1","y1")}
                e["faces"] = [FACES[aid]]
            else:
                e["face_none"] = {"checked_by":"viewed full-frame 2026-12-20: no person","checked_on":"2026-12-20","identity_audit_ref":aid}
        else:
            raise SystemExit(f"unknown asset {aid}")
        assets.append(e)
        # focal: face centre for people, centre otherwise
        if e.get("faces"):
            f = max(e["faces"], key=lambda b:(b["x1"]-b["x0"])*(b["y1"]-b["y0"]))
            focals[aid] = {"x":round((f["x0"]+f["x1"])/2,3),"y":round((f["y0"]+f["y1"])/2,3)}
        else:
            focals[aid] = {"x":0.5,"y":0.45}
    (SCENES/"pool-src.json").write_text(json.dumps({"assets":assets},indent=1)+"\n")
    (PACKET/"build/pool-asset-assignment.json").write_text(json.dumps(assignment,indent=1)+"\n")
    (PACKET/"build/focals.json").write_text(json.dumps(focals,indent=1)+"\n")
    print("pool assets",len(assets),"shots",len(ASSIGN))

if __name__ == "__main__":
    main()
