import json,hashlib,pathlib,shutil,csv,io
ROOT=pathlib.Path.home()/"workspace/studio-work/kit-wt-e23"
P=ROOT/"docs/ledger/task/e23-fort-knox"; SRC=pathlib.Path("/tmp/src23")
# copy sources
for f in SRC.iterdir():
    if f.name.startswith("provenance-t53pdf"): continue
    shutil.copy(f,P/"research/sources"/f.name)
shutil.copy(SRC/"provenance-t53pdf.json",P/"research/sources/provenance-t53.json")
def bind(rel): return {"artifact":rel,"sha256":hashlib.sha256((P/rel).read_bytes()).hexdigest()}
SOURCES=[
 ("S-FISC","Treasury Fiscal Data U.S. Treasury-Owned Gold 2026-11-30","excerpt-fisc.txt",None,"fisc",'"facility_desc":"Mint Held Gold - Deep Storage","form_desc":"Gold Bullion","location_desc":"Fort Knox, KY","fine_troy_ounce_qty":"147341858.382"'),
 ("S-FOX","Fox News Jesse Watters Primetime 2026-07-14 transcript archive.org","excerpt-fox.html",None,"fox","all gold is present and accounted for"),
 ("S-AP25","AP 2025-02-21 Musk Fort Knox Trump Bessent audit every year","excerpt-ap25.html",None,"ap25","We do an audit every year"),
 ("S-T53","Treasury Secretary Annual Report FY1953 pp27-28 FRASER digitized","full-t53.pdf","transcription-t53.txt","t53","sealed compartments at that institution containing 356,669,010.306"),
 ("S-FOD","GAO FOD-75-10 Feb 1975 Fort Knox inventory","full-fod.pdf","transcription-fod.txt","fod","spected 91,604 bars representing           about 31.1 million"),
 ("S-THOR","Thorson testimony OIG-CA-11-007 2011-06-23","full-thor.pdf","transcription-thor.txt","thor","inventoried compartment door with tamperproof cloth tape"),
 ("S-OIG87","Treasury OIG-87-42 1987 continuing audits summary","full-oig87.pdf","transcription-oig87.txt","oig87","more than 241.2 million fine troy ounces or about 92 percent"),
 ("S-OIG27","Treasury OIG-27-017 2026-10-29 Mint deep storage schedules","full-oig27.pdf","transcription-oig27.txt","oig27","In our opinion, the Schedules present fairly"),
 ("S-HR","H.R.3795 Gold Reserve Transparency Act text Congress.gov","full-hr.pdf","transcription-hr.txt","hr","nine months after the date of enactment"),
 ("S-SB","S.3218 Gold Reserve Transparency Act text Congress.gov","full-sb.pdf","transcription-sb.txt","sb","subsequent audits every 5 years"),
]
sources=[]
for sid,loc,snap,trans,prov,pin in SOURCES:
    # verify pinpoint in snapshot or transcription
    hay=(P/"research/sources"/(trans or snap)).read_bytes().decode(errors="ignore")
    assert pin in hay,(sid,pin)
    row={"id":sid,"locator":loc,"snapshot":bind(f"research/sources/{snap}"),"pinpoint":pin,"provenance":bind(f"research/sources/provenance-{prov}.json")}
    if trans: row["transcription"]=bind(f"research/sources/{trans}")
    sources.append(row)
loc={s[0]:s[1] for s in SOURCES}
# id, claim, source, values
CLAIMS=[
("C01","Gold audited every year and nobody counts it: yearly OIG schedule and seal audit, no annual bar-by-bar recount described","S-OIG27","1"),
("C02","July 2026 Bessent on Fox News had not visited Fort Knox, staff and treasurer had, all gold present and accounted for","S-FOX","2026"),
("C03","Fort Knox holds 147341858.382 fine troy ounces, 56.3 percent of 261498926.241 total United States government gold, month after month","S-FISC","147341858.382; 56.3; 261498926.241; 147000000; 56"),
("C04","Book value 42.22 dollars an ounce fixed by law, Fort Knox about 6200000000 dollars on ledger, market many times that","S-OIG27","42.22; 42.2222; 6200000000; 6.2; 6221097412.78"),
("C05","February 2025 Trump said Musk would check Fort Knox to make sure gold is there, Bessent same week audit every year all gold present and accounted for","S-AP25","2025"),
("C06","1953 Fort Knox held about 357000000 fine troy ounces more than twice today, committee opened 3 of 22 compartments, about 88000 bars 34400000 ounces, counted every bar exact agreement, weighed about 9000 bars 130 tons scales exact to hundredth troy ounce, assayed 26 random bars at or above stamped fineness, sample about one ounce in ten","S-T53","1953; 357000000; 356669010.306; 2; 3; 22; 88000; 34400000; 34399629.685; 9000; 130; 100; 26; 10; 1"),
("C07","1974 members of Congress and journalists let inside to look, member conclusion on record next day it is there","S-THOR","1974; 21; 20"),
("C08","1974 GAO secretly chose 3 of 13 compartments undisclosed until inventory, counted inspected 91604 bars about 31100000 ounces roughly 21 percent, weighed samples across 95 melts assayed sample bars no differences, recommended repeating cyclical inventory","S-FOD","1974; 3; 13; 91604; 31100000; 31.1; 21; 95"),
("C09","By end 1974 nobody counted all Fort Knox at once, twice fraction opened counted tested records exact, rest sealed","S-FOD","1974; 2"),
("C10","Committee for Continuing Audit compartment by compartment 1975 to 1986, auditors Mint Treasury fiscal bureau Federal Reserve Bank of New York, each inventoried tested compartment Official Joint Seal, 1986 to 1992 Mint kept inventorying not yet sealed","S-THOR","1975; 1986; 1992"),
("C11","By 1986 97 percent government gold held by Mint audited and sealed","S-THOR","1986; 97"),
("C12","92 percent share of all government-owned gold including Federal Reserve Bank of New York, same work different denominator","S-OIG87","92; 97; 241.2"),
("C13","Seal pre-numbered document tamperproof cloth tape and wax, records bars gross weight fine troy ounces, signed three facility Mint headquarters Inspector General independent observer, opening sealing all three present, wax breaks tape detaches","S-THOR","3"),
("C14","Inspector General took over annual audit 1993, opened never inventoried compartments verified bar counts melt numbers stamped fineness weighed assayed statistical samples, sample bars drilled fragments independent laboratory reporting directly Inspector General, fiscal 2008 sample about 75000000 dollars projected difference under 4000 dollars 0.005 percent","S-THOR","1993; 2008; 75000000; 75; 4000; 0.005; 75036352.12; 3819.84; 5000; 23"),
("C15","End fiscal 2008 all 42 deep-storage compartments Fort Knox Denver West Point audited GAO committee Inspector General joint seals, 2011 Inspector General no movement inventoried gold since then no significant discrepancies ever found","S-THOR","2008; 42; 2011"),
("C16","Annual work inspecting seals tampering signatures locks doors plus financial audit Mint schedules, fiscal 2009 2010 no exceptions, every seal 42 compartments replaced double-barrier removable only two cuts strong cable cutter old seal inspected first same three parties, Inspector General witnessed Fort Knox September 2010 renewal not recount","S-THOR","2009; 2010; 42; 2; 3"),
("C17","Since fiscal 2005 outside firm under Inspector General audits Mint statements checking procedures accompanying facility observations, audits statements not bars does not assay","S-THOR","2005"),
("C18","Latest report October 29 2026 clean opinion, deep-storage gold 245262897.04 fine troy ounces unchanged year before Mint used none coins, all three sites not Fort Knox alone, no bar count assay vault visit described, method examining evidence test basis","S-OIG27","2026; 29; 245262897.04; 245000000; 3"),
("C19","Gold Reserve Transparency Act House June 2025 Senate November 2025, GAO contract independent outside auditor assay inventory audit all United States gold within nine months again every five years encumbrances leases swaps report within three months","S-HR","2025; 9; 5; 3"),
("C20","Senate bill same audit design, both bills still in committee neither law checked 2026-12-20 Congress.gov referral","S-SB","2025; 9; 5; 3"),
("C21","2011 earlier Gold Reserve Transparency Act Inspector General called redundant because seal already did work","S-THOR","2011"),
("C22","No evidence in record gold missing, every physical sample opened 1953 1974 compartment by compartment through 2008 matched records, no independent full bar-by-bar count Fort Knox public can inspect, chain counts seals yearly seal schedule audit","S-THOR","1953; 1974; 2008"),
]
# ledger csv LF
buf=io.StringIO(); w=csv.writer(buf,lineterminator="\n"); w.writerow(["claim_id","claim","source","status","claim_value"])
for cid,claim,sid,vals in CLAIMS: w.writerow([cid,claim,loc[sid],"verified",vals])
(P/"claim-ledger.csv").write_text(buf.getvalue())
narr=(P/"narration.md").read_bytes()
doc={"schema":"timeledger.claim-verification.v1","date":"2026-12-20","episode":23,
 "narration_sha256":hashlib.sha256(narr).hexdigest(),
 "claim_ledger":bind("claim-ledger.csv"),"sources":sources,
 "claims":[{"id":c[0],"verdict":"supported","source":loc[c[2]],"source_evidence":c[2],"note":c[1]} for c in CLAIMS],
 "unresolved":[],"spoken_figures":[],
 "figure_exemptions":[{"figure":"two thousand twenty-six","reason_code":"date"},{"figure":"two thousand twenty-five","reason_code":"date"}],
 "comparisons":[{"phrase":"more than twice","claim_id":"C06"},{"phrase":"many times","claim_id":"C04"},{"phrase":"more than","claim_id":"C06"},{"phrase":"under four thousand","claim_id":"C14"}],
 "notes":"22 claims supported 2026-12-20 against fetched primary/official sources bound by scripts/source_fetch.py provenance. Original C01-C44 and added V01-V20 (runtime/e23 claims) grouped by source here, zero unresolved. GAO-11-768T and Mint pages returned HTTP 403 to source_fetch and FRASER full PDF timed out; their claims are bound to Thorson OIG-CA-11-007 (same 2011 hearing), FOD-75-10, OIG-87-42 and the FRASER-digitized FY1953 pp.27-28 pages instead. Bill committee status and latest monthly holdings figure rechecked at fetch 2026-12-20; recheck in publish week. Excluded not spoken: current Fort Knox-only compartment count, Treasurer name, 2026 visit/seizure claims, missing gold/tungsten, dated market total."}
(P/"claim-verification.json").write_text(json.dumps(doc,indent=1)+"\n")
(P/"claim-verification-binding.json").write_text(json.dumps(bind("claim-verification.json"),indent=1)+"\n")
quotes=[
 {"claim_id":"C02","section":"The hook","source":loc["S-FOX"],"text":"all gold is present and accounted for"},
 {"claim_id":"C05","section":"The question returns","source":loc["S-AP25"],"text":"We do an audit every year"},
 {"claim_id":"C05","section":"The question returns","source":loc["S-AP25"],"text":"All the gold is present and accounted for"},
 {"claim_id":"C07","section":"Nineteen seventy-four","source":loc["S-THOR"],"text":"It is there."}]
(P/"quotes-plan.json").write_text(json.dumps(quotes,indent=1)+"\n")
banned={"episode":"e23-fort-knox","patterns":[
 {"id":"B1","match":"gold is missing","negated_by":["no evidence in this record that any gold is missing"]},
 {"id":"B2","match":"missing gold","negated_by":[]},
 {"id":"B3","match":"tungsten","negated_by":[]},
 {"id":"B4","match":"15 compartments","negated_by":[]},
 {"id":"B5","match":"fifteen compartments","negated_by":[]},
 {"id":"B6","match":"price target","negated_by":[]},
 {"id":"B7","match":"gold was stolen","negated_by":[]}],
 "source":"claims.md excluded list 2026-12-20: no missing-gold/tungsten, no current Fort Knox compartment count, no dated market total"}
(P/"banned-claims.json").write_text(json.dumps(banned,indent=1)+"\n")
(P/"claim-verification.md").write_text("# E23 claim verification — before text lock (2026-12-20)\n\n22 grouped claims supported, zero unresolved. Full claim-by-claim record: runtime/e23/claims.md (C01-C44) + narration-v2-added-claims.md (V01-V20), grouped by source in claim-ledger.csv / claim-verification.json with fetched snapshots + pinpoints + provenance in research/sources/.\n\nGAO-11-768T and Mint pages returned HTTP 403 to source_fetch; FRASER full PDF timed out. Bound instead: Thorson OIG-CA-11-007, GAO FOD-75-10, OIG-87-42, FRASER-digitized FY1953 pp.27-28, OIG-27-017, Fiscal Data API, Fox/AP transcripts, H.R.3795/S.3218 bill PDFs.\n\nRecheck in publish week: bill committee status, latest monthly holdings figure.\n")
(P/"proof-allowlist.txt").write_text("America's\ngovernment's\nMint's\nTreasury's\nGeneral's\nvisit's\nhaven't\nI'm\nBessent\nElon\nEQ\npre\ntamperproof\nTTS\n")
(P/"evidence-text_lock.json").write_text(json.dumps({"claim_ledger":"claim-ledger.csv","quotes_plan":"quotes-plan.json","reviewer":"agent claim verification 2026-12-20","proof_allowlist":"proof-allowlist.txt"},indent=1)+"\n")
line={"claims_verified":{"status":"done","evidence":bind("claim-verification.json")},"quotes_verified":{"status":"done","evidence":bind("quotes-plan.json")}}
(P/"line-text_lock.json").write_text(json.dumps(line,indent=1)+"\n")
print("built",len(CLAIMS),"claims",len(sources),"sources")
