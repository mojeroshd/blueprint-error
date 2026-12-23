#!/usr/bin/env python3
"""E26 cues: locked sentences timed by ASR word alignment (acoustic starts)."""
import difflib,json,pathlib,re
ROOT=pathlib.Path.home()/"workspace/studio-work"
P=ROOT/"kit-wt-e26/docs/ledger/task/e26-marshall-plan"; V=ROOT/"kit-wt-e26/runtime/e26/voice"; S=ROOT/"kit-wt-e26/runtime/e26/scenes"
spec=json.load(open(V/"spec.json")); total=json.load(open(V/"master-record.json"))["master_s"]
sentences=[]
for part in spec["parts"]:
 for para in part["text"].split("\n\n"):
  sentences += [s.strip() for s in re.split(r'(?<=[.!?])\s+(?=[A-Z"])',para) if s.strip()]
# section per sentence from narration.md order
secs=[]; cur=None
for line in (P/"narration.md").read_text().splitlines():
 if line.startswith("### "): cur=line[4:].strip()
print(len(sentences),"sentences")
words=json.load(open(V/"asr-words.json"))["words"]
def norm(s): return re.sub(r"[^a-z0-9]","",s.lower())
locked=[]
for si,sent in enumerate(sentences):
 for t in sent.split():
  if norm(t): locked.append((norm(t),si))
asr=[]
for w in words:
 for part in w["word"].split():
  if norm(part): asr.append((norm(part),w["start"]))
sm=difflib.SequenceMatcher(a=[t for t,_ in locked],b=[t for t,_ in asr],autojunk=False)
start={}
for tag,i1,i2,j1,j2 in sm.get_opcodes():
 if tag in ("equal","replace"):
  for k in range(min(i2-i1,j2-j1)):
   si=locked[i1+k][1]
   if si not in start: start[si]=asr[j1+k][1]
print("matched",len(start),"ratio",round(sm.ratio(),3))
# Repair: difflib loses number-dense sentences (ASR compresses
# number words to digits). Re-anchor every sentence whose start
# is missing/duplicated by sequential search for its first
# distinctive (non-number) tokens in the ASR stream.
NUM={"zero","one","two","three","four","five","six","seven","eight","nine","ten","eleven","twelve","thirteen","fourteen","fifteen","sixteen","seventeen","eighteen","nineteen","twenty","thirty","forty","fifty","sixty","seventy","eighty","ninety","hundred","thousand","million","billion","point","half","first","second","third"}
def anchor(si,after_t):
 toks=[norm(t) for t in sentences[si].split() if norm(t) and norm(t) not in NUM and not norm(t).isdigit()][:4]
 best=None
 for j in range(len(asr)-len(toks)+1):
  if asr[j][1]<=after_t: continue
  score=sum(1 for k,t in enumerate(toks) if asr[j+k][0]==t)
  if score>=max(2,len(toks)-1):
   return asr[j][1]
 return None
prev=0.0
for si in range(len(sentences)):
 st=start.get(si)
 if st is None or st<=prev:
  fixed=anchor(si,prev)
  print("reanchor",si+1,st,"->",fixed)
  if fixed is not None: start[si]=fixed; st=fixed
 if st is not None and st>prev: prev=st
print("matched after repair",len(start))
# section names by sentence index ranges from spec sections
sec_ranges=[]; idx=0
# recount sentences per section via narration
cur=None; counts={}
for line in (P/"narration.md").read_text().splitlines():
 if line.startswith("## Trap"): break
 if line.startswith("### "): cur=line[4:].strip(); counts[cur]=0
 elif cur and line.strip() and not line.startswith("#") and not line.startswith("[SEAM"):
  counts[cur]+=len([s for s in re.split(r'(?<=[.!?])\s+(?=[A-Z"])',line.strip()) if s.strip()])
sec_of=[]
for name,c in counts.items(): sec_of += [name]*c
print(counts,len(sec_of))
spans=[]; last=0.0
for i,sent in enumerate(sentences):
 st=start.get(i,last); last=st
 spans.append({"id":f"E26_{i+1:03d}","para":sec_of[i] if i<len(sec_of) else "","beat":sec_of[i] if i<len(sec_of) else "","text":sent,"span_start":round(st,3)})
for i,sp in enumerate(spans):
 sp["span_end"]=round(spans[i+1]["span_start"] if i+1<len(spans) else total,3)
spans[0]["span_start"]=0.0
json.dump({"spans":spans},open(S/"cues.json","w"),indent=1)
def srt_t(t):
 h=int(t//3600);m=int(t%3600//60);s=t%60;return f"{h:02d}:{m:02d}:{s:06.3f}".replace(".",",")
(S/"captions.srt").write_text("\n".join(f"{i+1}\n{srt_t(sp['span_start'])} --> {srt_t(sp['span_end'])}\n{sp['text']}\n" for i,sp in enumerate(spans)))
for sp in spans: print(sp["id"],sp["span_start"],sp["text"][:80])
