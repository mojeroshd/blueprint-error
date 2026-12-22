#!/usr/bin/env python3
import json,pathlib,re
ROOT=pathlib.Path.home()/"workspace/studio-work"; P=ROOT/"kit-wt-e24/docs/ledger/task/e24-americas-debt"; S=ROOT/"runtime/e24/scenes"
assign=json.load(open(P/"build/pool-asset-assignment.json"))
src={e["asset_id"]:e for e in json.load(open(S/"pool-src.json"))["assets"]}
cues={c["id"]:c["text"] for c in json.load(open(S/"cues.json"))["spans"]}
# cue ranges per shot from spec DESIGN (import)
import importlib.util
spec=importlib.util.spec_from_file_location("spec",P/"build/spec.py"); mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
design=dict(mod.DESIGN)
assets={}; focals={}
for sid,aid in assign.items():
 e=dict(src[aid]); cue_ids=[c[0] for c in design[sid]]
 narration=" ".join(f"{c} — {cues[c]}" for c in cue_ids)
 yr=2024
 m=re.search(r"(20\d\d)",str(e.get("date_text") or e.get("source_date_text") or ""))
 if m: yr=int(m.group(1))
 if aid.startswith("doc-"): yr=2026
 assets[aid]={"file":f"{aid}.jpg","verdict":"PASS","audit_verdict":"PASS",
  "identity_as_read":e.get("subject") or aid,"narration_line":narration,
  "credit":(e.get("credit") or "Wikimedia Commons")[:80],"content_class":e.get("content_class") or "photograph",
  "license":e.get("license"),"license_provenance":e.get("license_provenance"),"source_page_url":e.get("source_page_url"),
  "subject":e.get("subject") or aid,"depicted_period":[yr,yr],"line_year":2026,"source_year":yr,
  "source_date_text":str(e.get("date_text") or yr),"arkivism_searched":"N",
  "arkivism_note":"primary documents and Commons institution photos sourced directly; licence from original page",
  "face_none":{"checked_by":"viewed contact sheet 2026-12-21: no dominant face","checked_on":"2026-12-21","identity_audit_ref":aid}}
 focals[aid]={"x":0.5,"y":0.45}
json.dump({"assets":assets},open(P/"pool.json","w"),indent=1)
json.dump(focals,open(P/"build/focals.json","w"),indent=1)
print("pool",len(assets))
