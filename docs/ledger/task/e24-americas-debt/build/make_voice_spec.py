import re,json,hashlib,pathlib
ROOT=pathlib.Path.home()/"workspace/studio-work/kit-wt-e24"; P=ROOT/"docs/ledger/task/e24-americas-debt"
narr=(P/"narration.md").read_text()
work=pathlib.Path.home()/"workspace/studio-work/runtime/e24/voice"; (work/"candidates").mkdir(parents=True,exist_ok=True)
parts=[]; sections=[]; part=None; sec=None; buf=[]
def flush_sec():
    global buf
    if sec and part:
        body="\n\n".join(x.strip() for x in buf if x.strip())
        sections.append({"section":sec,"words":len(body.split()),"chars":len(body),"sentences":len(re.findall(r'[.!?](?:\s|$)',body))})
        part["texts"].append(body)
    buf=[]
for line in narr.splitlines():
    if line.startswith("## Part "):
        flush_sec(); sec=None
        part={"part":int(line.split()[-1]),"texts":[]}; parts.append(part); continue
    if line.startswith("## Trap"): flush_sec(); sec=None; part=None; continue
    if line.startswith("### "): flush_sec(); sec=line[4:].strip(); continue
    if line.startswith("[SEAM"): continue
    if sec: buf.append(line)
flush_sec()
out=[]
for p in parts:
    text="\n\n".join(p["texts"])
    out.append({"part":p["part"],"style":"Investigative, conversational","delivery":text,"text":text,"words":len(text.split()),"chars":len(text),"sentences":len(re.findall(r'[.!?](?:\s|$)',text))})
spec={"episode":24,"model":"gemini-3.8-flash-tts","voice":"Charon","provider":"gemini_interactions_tts","mode":"two-part-owner-verdict-2026-12-12","flat_style":"Investigative, conversational","locked_sha256":hashlib.sha256((P/"narration.md").read_bytes()).hexdigest(),"split":"The largest single holder -> The domestic ledger (seam chapter card WHO GETS PAID?)","max_characters_per_request":16000,"sections":sections,"parts":out}
(work/"spec.json").write_text(json.dumps(spec,indent=1))
print([(p["part"],p["words"],p["chars"],p["sentences"]) for p in out]); print(sections)
