import json,os,pathlib,base64,urllib.request,time
V=pathlib.Path.home()/"workspace/studio-work/runtime/e23/voice-v2"; mp3=V/"candidates/P2-main.asr.mp3"
for i in range(3):
    try:
        payload={"contents":[{"parts":[{"text":"Transcribe this narration audio exactly, word for word. Then on a new line write FLAGGED: followed by any garbled, missing, or mispronounced words you heard, or NONE."},{"inline_data":{"mime_type":"audio/mpeg","data":base64.b64encode(mp3.read_bytes()).decode()}}]}]}
        req=urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models/gemini-3.8-flash:generateContent",data=json.dumps(payload).encode(),headers={"x-goog-api-key":os.environ["GEMINI_API_KEY"],"Content-Type":"application/json"})
        d=json.load(urllib.request.urlopen(req,timeout=300)); text=d["candidates"][0]["content"]["parts"][0]["text"]
        (V/"gem-p2.txt").write_text(text); print(len(text),text.strip()[-200:]); break
    except Exception as e: print("retry",e); time.sleep(10)
