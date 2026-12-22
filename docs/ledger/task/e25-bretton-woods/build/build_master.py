import json,pathlib,subprocess,hashlib
V=pathlib.Path.home()/"workspace/studio-work/kit-wt-e25/runtime/e25/voice"
# part2 loudness match: +1.7dB (r5 measured -19.64 vs -17.96 LUFS) + gentle comp; insert 1.6s seam silence
subprocess.run(["ffmpeg","-y","-v","error","-i",str(V/"candidates/P1-main.wav"),
 "-f","lavfi","-t","1.6","-i","anullsrc=r=24000:cl=mono",
 "-i",str(V/"candidates/P2-main.wav"),
 "-filter_complex","[2:a]volume=-0.24dB,acompressor=threshold=-18dB:ratio=2:attack=20:release=250[p2];[0:a][1:a][p2]concat=n=3:v=0:a=1[out]",
 "-map","[out]","-c:a","pcm_s16le",str(V/"narration-master.wav")],check=True)
def dur(p): return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(p)]))
d1,d2,dm=dur(V/"candidates/P1-main.wav"),dur(V/"candidates/P2-main.wav"),dur(V/"narration-master.wav")
print(d1,d2,dm,hashlib.sha256((V/"narration-master.wav").read_bytes()).hexdigest())
words=[]
for part,off in [(1,0.0),(2,d1+1.6)]:
    d=json.load(open(V/f"asr-p{part}.json"))
    for w in d["words"]: words.append({"word":w["word"],"start":round(w["start"]+off,3),"end":round(min(w["end"]+off,dm),3)})
words=[w for w in words if w["end"]>w["start"]]
json.dump({"words":sorted(words,key=lambda w:w["start"])},open(V/"asr-words.json","w"),indent=1)
print("words",len(words),words[0],words[-1])
# silences via ffmpeg silencedetect
r=subprocess.run(["ffmpeg","-i",str(V/"narration-master.wav"),"-af","silencedetect=noise=-45dB:d=0.15","-f","null","-"],capture_output=True,text=True)
import re
starts=[float(x) for x in re.findall(r"silence_start: ([\d.]+)",r.stderr)]
ends=[float(x) for x in re.findall(r"silence_end: ([\d.]+)",r.stderr)]
sil=[{"start":s,"end":e} for s,e in zip(starts,ends)]
json.dump(sil,open(V/"silences.json","w"),indent=1); print("silences",len(sil))
