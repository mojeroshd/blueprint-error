import json,os,pathlib,subprocess,base64,urllib.request
V=pathlib.Path.home()/"workspace/studio-work/runtime/e23/voice-v2"
for part in (1,2):
    wav=V/"candidates"/f"P{part}-main.wav"; mp3=wav.with_suffix(".asr.mp3")
    subprocess.run(["ffmpeg","-y","-v","error","-i",str(wav),"-ac","1","-ar","16000","-b:a","64k",str(mp3)],check=True)
    out=V/f"asr-p{part}.json"
    r=subprocess.run(["curl","-sS","--retry","2","https://api.groq.com/openai/v1/audio/transcriptions","-H","Authorization: Bearer "+os.environ["GROQ_API_KEY"],"-F",f"file=@{mp3}","-F","model=whisper-large-v3","-F","response_format=verbose_json","-F","timestamp_granularities[]=word","-F","language=en","-o",str(out)],capture_output=True,text=True)
    print("groq",part,r.returncode,r.stderr[-200:])
    d=json.load(open(out)); print(" words",len(d.get("words",[])),"dur",d.get("duration"), d.get("text","")[:120])
    payload={"contents":[{"parts":[{"text":"Transcribe this narration audio exactly, word for word. Then on a new line write FLAGGED: followed by any garbled, missing, or mispronounced words you heard, or NONE."},{"inline_data":{"mime_type":"audio/mpeg","data":base64.b64encode(mp3.read_bytes()).decode()}}]}]}
    req=urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models/gemini-3.8-flash:generateContent",data=json.dumps(payload).encode(),headers={"x-goog-api-key":os.environ["GEMINI_API_KEY"],"Content-Type":"application/json"})
    d=json.load(urllib.request.urlopen(req,timeout=300)); text=d["candidates"][0]["content"]["parts"][0]["text"]
    (V/f"gem-p{part}.txt").write_text(text); print(" gem",part,len(text),text.strip()[-160:].replace("\n"," "))
