#!/usr/bin/env python3
"""E11 surgical Render #3 fix (owner-authorized, 6 P0):
1 voice 01:43: whole narration re-synthesized ONE TTS request (Charon,
  seed=11 sent; API accepted but two identical seeded requests differed
  -> seed ignored/nondeterministic). Paras 10-11 pitch-matched (F0
  120/116 -> ~106Hz) to rest (~103-109Hz).
2 diagram 01:18: HeroObject beam -> KineticStatement compartmentation chain.
3 card 01:54: DossierCastGrid sequential -> grid (all 5 visible).
4 polarity 02:44 broken edge removed (supply connected, warning kept);
  07:26 firefighters red-X checklist backing -> memorial photo, full phrase.
5 chart 03:00: empty timeline/'nineteen' -> NumberCard2 GBP419,000 vs
  GBP293,368 label.
6 glitches 03:56/09:06: tail static bursts at part seams; single take
  removes seam, narration tail faded, no SFX.
Retime all shots/cues by word-index mapping old->new alignment.
"""
import json, subprocess, pathlib, hashlib, shutil, re
E=pathlib.Path.home()/"workspace/blueprint-error-work/e11-grenfell-tower"; S=E/"stage2"; P=E/"project"; A=E/"audio"
def run(c): subprocess.run(c,check=True,capture_output=True,text=True)
def dur(f): return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(f)]))

# --- audio: pitch-match paras 10-11, tail fade, stem+tail ---
src=E/"voice/candidates/R3-single.wav"
run(["ffmpeg","-y","-v","error","-i",str(src),"-filter_complex",
 "[0:a]asplit=3[a][b][c];"
 "[a]atrim=0:357.3,asetpts=N/SR/TB[a1];"
 "[b]atrim=357.3:437.4,asetpts=N/SR/TB,rubberband=tempo=1.0:pitch=0.90:formant=preserved[b1];"
 "[c]atrim=437.4,asetpts=N/SR/TB[c1];"
 "[a1][b1][c1]concat=n=3:v=0:a=1,aresample=48000,afade=t=out:st=526.6:d=0.6,apad=pad_dur=2,volume=-1.0dB[out]",
 "-map","[out]",str(S/"narration-stem.wav")])
stem=dur(S/"narration-stem.wav"); film=stem+4.0
print("stem",stem,"film",film)
words=json.load(open(S/"words-r3.json"))
json.dump(words,open(S/"words.json","w"),indent=1)
json.dump({"stem_s":round(stem,3),"p1_s":round(stem-2,3),"seam_part2_start_s":None,
 "bridge_s":0,"tail_s":2.0,"tempo":1.0,"words":len(words),
 "last_word_end_s":words[-1]["end"],"single_take":True,"seed_sent":11,
 "seed_honored":False},open(S/"audio-join.json","w"),indent=1)
# captions
cues=[];cur=[]
for w in words:
 cur.append(w)
 if (w["word"].endswith((".","?","!")) and len(cur)>=5) or len(cur)>=12:
  cues.append(cur);cur=[]
if cur:cues.append(cur)
def ts(t):
 h=int(t//3600);m=int(t%3600//60);s=t%60
 return f"{h:02d}:{m:02d}:{s:06.3f}".replace(".",",")
(S/"captions.srt").write_text("".join(f"{i}\n{ts(c[0]['start'])} --> {ts(c[-1]['end'])}\n{' '.join(w['word'] for w in c)}\n\n" for i,c in enumerate(cues,1)))
# cues.json spans (same chunking, no seam)
paras=[p.strip() for p in (S/"narration-locked.txt").read_text().split("\n\n") if p.strip()]
para_of=[]
for pi,p in enumerate(paras,1): para_of+=[pi]*len(p.split())
beats=[(2,"cold-open"),(4,"1-the-wall"),(7,"2-the-decisions"),(9,"3-the-tests"),(10,"4-stay-put"),(12,"5-the-night"),(13,"ending-ledger")]
def beat_of(p):
 for hi,b in beats:
  if p<=hi:return b
 return beats[-1][1]
toks=[w["word"] for w in words]; bounds=set();s=0
for p in paras:s+=len(p.split());bounds.add(s)
spans=[];cur=0
for e in [i+1 for i,w in enumerate(toks) if w.endswith((".","?","!"))]:
 if e-cur>=18 or e in bounds:
  if e>cur:spans.append((cur,e));cur=e
if cur<len(toks):spans.append((cur,len(toks)))
cues_out=[];cues_end=round(words[-1]["end"]+1.0,3)
for i,(a,b) in enumerate(spans,1):
 span_start=0.0 if i==1 else cues_out[-1]["span_end"]
 span_end=cues_end if b==len(toks) else round(words[b]["start"],3)
 cues_out.append({"id":f"E11_S{i:03d}","para":str(para_of[a]),"beat":beat_of(para_of[a]),
  "text":" ".join(toks[a:b]),"span_start":round(span_start,3),"span_end":round(span_end,3),
  "cue_start":round(span_start,3),"cue_end":round(span_end,3)})
json.dump({"spans":cues_out},open(S/"cues.json","w"),indent=1)
print("cues",len(cues_out))
tool=pathlib.Path.home()/"workspace/blueprint-error-work/blueprint-error/TOOLCHAIN/FROZEN_FORMAT_V1/tools/narration_alignment.py"
run(["python3","-B",str(tool),"build","--narration",str(S/"narration-locked.txt"),
     "--asr",str(S/"words.json"),"--out",str(S/"narration-alignment.json")])
shutil.copyfile(S/"narration-alignment.json",S/"narration-alignment-sealed.json")

# --- bed + mix to -14.5 LUFS ---
run(["python3",str(S/"make_bed.py")])
def lufs(f):
 out=subprocess.run(["ffmpeg","-i",str(f),"-af","loudnorm=print_format=json","-f","null","-"],
                    capture_output=True,text=True).stderr
 m=re.search(r'"input_i"\s*:\s*"(-?[\d.]+)"',out); return float(m.group(1))
pre,post=7.8,-0.07
for _ in range(4):
 run(["python3",str(S/"mix_audio.py"),str(pre),str(post)])
 got=lufs(S/"audio-master.wav"); print("master LUFS",got,"pre",pre,"post",post)
 if abs(got+14.5)<0.08:break
 post+=(-14.5-got)
print("final LUFS",lufs(S/"audio-master.wav"))

# --- shotlist retime + visual fixes ---
old_words=json.load(open(S/"words-r3.json"))  # placeholder replaced below
old_words=json.load(open(E/"stage2-backup-pass2b/words.json"))
assert len(old_words)==len(words)==1523
def remap(t):
 # old time -> word index (interp on starts) -> new time
 starts=[w["start"] for w in old_words]
 if t<=0:return 0.0
 if t>=old_words[-1]["end"]:
  return round(words[-1]["end"]+(t-old_words[-1]["end"]),3)
 import bisect
 i=bisect.bisect_right(starts,t)-1
 if i>=len(starts)-1:return round(words[-1]["start"],3)
 frac=(t-starts[i])/max(0.01,starts[i+1]-starts[i])
 return round(words[i]["start"]+frac*(words[i+1]["start"]-words[i]["start"]),3)
s=json.load(open(S/"shotlist.json")); shots=s["shots"]
SCALE_KEYS={"out","titleAt","onset_s","highlightStartFrame"}
def scale_props(o,ratio):
 if isinstance(o,dict):
  for k,v in list(o.items()):
   if k in ("reveal",) and isinstance(v,list):
    o[k]=[round(x*ratio,3) for x in v]
   elif k in ("steps",) and isinstance(v,list):
    o[k]=[round(x*ratio,3) for x in v]
   elif k in SCALE_KEYS and isinstance(v,(int,float)):
    o[k]=round(v*ratio,3)
   elif k=="at" and isinstance(v,(int,float)):
    o[k]=round(v*ratio,3)
   elif k in ("fromFrame","startFrame","stepFrames","drawFrames") and isinstance(v,(int,float)):
    o[k]=max(0,round(v*ratio))
   elif k in ("arriveFrames","edgeStarts") and isinstance(v,list):
    o[k]=[round(x*ratio) if isinstance(x,(int,float)) else x for x in v]
   else:
    scale_props(v,ratio)
 elif isinstance(o,list):
  for v in o:scale_props(v,ratio)
for sh in shots:
 o_start,o_end=sh["start"],sh["end"]
 sh["start"]=remap(o_start); sh["end"]=remap(o_end)
 if sh["end"]<=sh["start"]:sh["end"]=round(sh["start"]+0.5,3)
 sh["duration_s"]=round(sh["end"]-sh["start"],3)
 ratio=sh["duration_s"]/max(0.01,o_end-o_start)
 scale_props(sh["props"],ratio)
# contiguous + total
for i in range(len(shots)-1):
 if shots[i]["end"]!=shots[i+1]["start"]:
  shots[i]["end"]=shots[i+1]["start"];shots[i]["duration_s"]=round(shots[i]["end"]-shots[i]["start"],3)
shots[-1]["end"]=round(film,3);shots[-1]["duration_s"]=round(film-shots[-1]["start"],3)
s["total_s"]=round(film,3)
by={x["shot_id"]:x for x in shots}
# 2 diagram compartmentation
sh=by["E11_020"]; d=sh["duration_s"]
sh["template"]="KineticStatement"; sh["visual_kind"]="diagram"
sh["props"]={"camera":{"name":"slow-push-in","scaleFrom":1.0,"scaleTo":1.0,"txFrom":0,"txTo":0,"tyFrom":0,"tyTo":0},
 "focal":{"x":0.5,"y":0.45},
 "statement":{"text":"COMPARTMENTATION","headline":True,
   "groups":[{"text":"COMPARTMENTATION","at":0.1}],"reveal":[0.1,0.5],"out":round(d-0.05,2),"zone":"center"},
 "diagram":{"layout":"chain","purpose":"flow","title":"FIRE HELD IN ONE FLAT","titleAt":0.1,
  "nodes":[{"text":"FLAT 16 FIRE","sub":"ONE FLAT"},
           {"text":"CONCRETE WALLS","sub":"AND FLOORS"},
           {"text":"FIRE DOORS","sub":"CLOSED"},
           {"text":"STAY PUT","sub":"EVERYONE ELSE"}],
  "edges":[{"from":0,"to":1,"at":0.4},{"from":1,"to":2,"at":1.2},{"from":2,"to":3,"at":2.0}],
  "steps":[0.2,0.4,1.2,2.0],
  "step_anchors":[{"word":"compartmentation","onset_s":0.2},{"word":"concrete","onset_s":0.4},
                  {"word":"fire","onset_s":1.2},{"word":"stay","onset_s":2.0}],
  "out":round(d-0.05,2)},
 "band_none":"statement carries the mechanism; no document passage"}
# 3 dossier grid all five
sh=by["E11_030"]; sh["props"]["layout"]="grid"; sh["props"].pop("spotlight",None)
# 4a flow polarity: connected supply, warning kept
sh=by["E11_044"]
for e in sh["props"]["edges"]: e.pop("broken",None)
# 5 empty chart -> number card with both figures
sh=by["E11_048"]; d=sh["duration_s"]
sh["template"]="NumberCard2"
sh["props"]={"camera":{"name":"slow-push-in","scaleFrom":1.02,"scaleTo":1.15,"txFrom":-4,"txTo":4,"tyFrom":0,"tyTo":0},
 "focal":{"x":0.5,"y":0.45},
 "value":{"text":"£419,000","unit":"SAVING","count":False,"reveal":[0.3,1.0],"out":round(d-0.05,2)},
 "label":{"text":"HARLEY QUOTED — £293,368 TOLD TO KCTMO","reveal":[0.8,1.1],"out":round(d-0.05,2)},
 "band_none":"number plate; no document passage"}
# 4b firefighters polarity
sh=by["E11_123"]
sh["asset"]={"file":"12-memorials-2018.jpg","backing_dimmed":True}
sh["asset_id"]="12-memorials-2018.jpg"; sh["credit"]="Carcharoth"
sh["props"]["quote"]["text"]="the bravery of firefighters"
s["version"]="stage2-shotlist-r3-2027-01-01"
json.dump(s,open(S/"shotlist.json","w"),indent=1)
json.dump(s,open(P/"src/shotlist.json","w"),indent=1)
frames=round(film*30); starts=[round(x["start"]*30) for x in shots]
seg=[{"shot":x,"from":starts[i],"durFrames":(starts[i+1] if i+1<len(starts) else frames)-starts[i]}
     for i,x in enumerate(shots)]
json.dump({"fps":30,"segments":[{"id":"E11","frames":frames,"w":1920,"h":1080,"shots":seg}]},
          open(P/"src/data.json","w"),indent=1)
from collections import Counter
print(Counter(x["template"] for x in shots),len(shots),"total",film)
for sid in ("E11_020","E11_030","E11_044","E11_048","E11_066","E11_123","E11_150"):
 x=by[sid];print(sid,round(x["start"],2),round(x["end"],2),x["template"])
