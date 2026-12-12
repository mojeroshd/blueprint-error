import hashlib, json, re
from pathlib import Path
WORK = Path('/home/hatch/workspace/studio-work/runtime/e21/voice')
PACKET = Path('/home/hatch/workspace/studio-work/kit-wt-e21/docs/ledger/task/e21-petrodollar')
raw_bytes = (PACKET/'narration.md').read_bytes()
LOCKED_SHA = hashlib.sha256(raw_bytes).hexdigest()
raw = raw_bytes.decode('utf-8')
body_text = raw[raw.index('## Exhibit'):]
sections=[]
for p in re.split(r'\n## ', body_text):
    if not p.strip(): continue
    name=p.split('\n',1)[0].strip().lstrip('# ').strip()
    body=p.split('\n',1)[1] if '\n' in p else ''
    sections.append({'section':name,'text':body.strip()})
assert [s['section'] for s in sections]==['Exhibit','Question','Rules','Machine','Warning','Break','Ledger','Echo']
for s in sections:
    s['words']=len(s['text'].split()); s['chars']=len(s['text'])
    s['sentences']=len(re.findall(r'[.!?](?=\s|$)',s['text']))
    print(s['section'],s['words'],'words',s['sentences'],'sentences')
delivery='\n\n'.join(s['text'] for s in sections)
# 2-part split (owner verdict 2026-12-12) at breath/section turn
# inside Warning: part 1 ends after payrolls sentence (cue 54),
# part 2 opens "The warning sign was visible to anyone buying fuel or food." (cue 55).
marker='The warning sign was visible to anyone buying fuel or food.'
assert delivery.count(marker)==1
i=delivery.index(marker)
part1=delivery[:i].rstrip(); part2=delivery[i:].strip()
assert (part1+' '+part2).split()==delivery.split()
for n,t in ((1,part1),(2,part2)):
    print('part',n,len(t.split()),'words',len(t),'chars')
spec={'episode':'e21-petrodollar','model':'gemini-3.8-flash-tts','voice':'Charon',
 'provider':'gemini_interactions_tts','mode':'two-part-owner-verdict-2026-12-12',
 'flat_style':'Investigative, conversational','locked_sha256':LOCKED_SHA,
 'split':'Warning, before "The warning sign was visible to anyone buying fuel or food." (cue 55 of 113)',
 'max_characters_per_request':16000,'sections':sections,
 'parts':[{'part':n,'style':'Investigative, conversational','delivery':t,'text':t,
           'words':len(t.split()),'chars':len(t),
           'sentences':len(re.findall(r'[.!?](?=\s|$)',t))}
          for n,t in ((1,part1),(2,part2))]}
(WORK/'spec.json').write_text(json.dumps(spec,indent=2),encoding='utf-8')
(WORK/'delivery.txt').write_text(delivery,encoding='utf-8')
(PACKET/'build/voice/spec.json').write_text(json.dumps(spec,indent=2),encoding='utf-8')
(PACKET/'build/voice/delivery.txt').write_text(delivery,encoding='utf-8')
print('locked',LOCKED_SHA)
print('spec sha256',hashlib.sha256((WORK/'spec.json').read_bytes()).hexdigest())
