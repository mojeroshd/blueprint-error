"""Explicit provider adapters. Stdlib cloud transport; optional local ASR, no auto-install."""
from __future__ import annotations
import base64, io, json, re, secrets, urllib.error, urllib.request, wave
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from .core import Blocked, canonical, local, sha, validate_words, pcm_wav_info

_http_status_sink = ContextVar('audioflow_http_status_sink', default=None)

@contextmanager
def capture_http_status(sink):
    """Bind response status reporting to this request, without changing adapters."""
    token = _http_status_sink.set(sink)
    try:
        yield
    finally:
        _http_status_sink.reset(token)

def _record_http_status(code):
    sink = _http_status_sink.get()
    if sink is not None and type(code) is int and 100 <= code <= 599:
        sink(code)

class ProviderHTTPFailure(Blocked):
    def __init__(self, code, message, response_headers=None):
        self.code=code; self.provider_message=message; self.response_headers=response_headers or {}
        super().__init__('Provider HTTP failure '+str(code)+': '+message+'; no retry or estimated fallback')

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        _record_http_status(code)
        raise Blocked('Credentialed requests must not redirect')

def product_user_agent():
    # Use the shipped release identifier rather than impersonating a browser or
    # relying on git, which is not present in exported kit installations.
    for parent in Path(__file__).resolve().parents:
        release=parent/'RELEASE.json'
        if release.is_file():
            try: version=json.loads(release.read_text())['release']
            except (OSError,ValueError,KeyError,TypeError):raise Blocked('Invalid kit release identity; no provider request sent') from None
            if not isinstance(version,str) or not re.fullmatch(r'[A-Za-z0-9._~-]+',version):raise Blocked('Invalid kit release identity; no provider request sent')
            return 'kit-builder/'+version
    raise Blocked('Kit release identity missing; no provider request sent')

def request(url,headers,body,timeout=240,max_bytes=128*1024*1024,*,method='POST'):
    if method not in ('POST','GET'):raise Blocked('Unsupported provider method')
    headers={k:v for k,v in headers.items() if k.lower()!='user-agent'}
    headers['User-Agent']=product_user_agent()
    req=urllib.request.Request(url,data=body,headers=headers,method=method)
    opener=urllib.request.build_opener(NoRedirect())
    try:
        with opener.open(req,timeout=timeout) as response:
            status = getattr(response,'status',None)
            if status is None and callable(getattr(response,'getcode',None)):
                status = response.getcode()
            _record_http_status(status)
            raw=response.read(max_bytes+1)
            if len(raw)>max_bytes:raise Blocked('Provider response exceeded configured safety limit')
            return raw
    except urllib.error.HTTPError as e:
        _record_http_status(e.code)
        if url in ('https://api.groq.com/openai/v1/audio/transcriptions',
                   'https://generativelanguage.googleapis.com/v1beta/interactions',
                   'https://api.groq.com/openai/v1/models',
                   'https://generativelanguage.googleapis.com/v1beta/models'):
            raw=e.read(65537)
            if len(raw)>65536:raise Blocked('Provider HTTP failure '+str(e.code)+'; error body exceeds safety limit; no retry') from None
            try:message=raw.decode('utf-8')
            except UnicodeDecodeError:raise Blocked('Provider HTTP failure '+str(e.code)+'; non-UTF-8 provider error; no retry') from None
            tokens=[headers.get('Authorization','').removeprefix('Bearer '), headers.get('x-goog-api-key','')]
            if any(token and token in message for token in tokens):raise Blocked('Provider HTTP failure '+str(e.code)+'; sensitive error withheld; no retry') from None
            allowed=('Server','CF-Ray','CF-Mitigated','Content-Type')
            safe_headers={name:e.headers.get(name) for name in allowed if e.headers and e.headers.get(name) and not any(token and token in e.headers.get(name) for token in tokens)}
            raise ProviderHTTPFailure(e.code,message,safe_headers) from None
        raise Blocked('Provider HTTP failure '+str(e.code)+'; no retry or estimated fallback') from None
    except (urllib.error.URLError,TimeoutError,OSError):raise Blocked('Provider connection failed; no retry or estimated fallback') from None

def models_list(provider,key):
    """One authenticated metadata GET; no synthesis, automatic retry or redirect."""
    if not isinstance(key,str) or not key.strip():raise Blocked('Provider key missing; no request sent')
    endpoints={
        'groq':('https://api.groq.com/openai/v1/models',{'Authorization':'Bearer '+key}),
        'gemini':('https://generativelanguage.googleapis.com/v1beta/models',{'x-goog-api-key':key}),
    }
    if provider not in endpoints:raise Blocked('Unsupported models-list provider; no request sent')
    url,headers=endpoints[provider]
    return request(url,headers,None,timeout=30,max_bytes=4*1024*1024,method='GET')

def validate_tts_config(cfg):
    if not isinstance(cfg,dict) or cfg.get('provider')!='gemini_interactions_tts':raise Blocked('Select the explicit tested-shape TTS adapter')
    if not all(isinstance(cfg.get(k),str) and cfg[k].strip() for k in ['model','voice','api_key_env']):raise Blocked('Configure a real TTS model, voice and private env name')
    limit=cfg.get('max_characters_per_request')
    if not isinstance(limit,int) or isinstance(limit,bool) or limit<1:raise Blocked('Explicit TTS request text limit required')
    if 'style' in cfg and not isinstance(cfg['style'],str):raise Blocked('TTS style must be separate text metadata')
    if 'seed' in cfg and (not isinstance(cfg['seed'],int) or isinstance(cfg['seed'],bool)):raise Blocked('TTS session seed must be an integer')
    if 'temperature' in cfg and (not isinstance(cfg['temperature'],(int,float)) or isinstance(cfg['temperature'],bool)):raise Blocked('TTS temperature must be a number')

def gemini_tts(text,cfg,key,send=request):
    validate_tts_config(cfg)
    if len(text)>cfg['max_characters_per_request']:raise Blocked('Source span exceeds configured provider turn limit; split the source explicitly before generation')
    content={'type':'text','text':text}
    if cfg.get('style'):content['annotations']=[{'type':'speech_metadata','style':cfg['style']}]
    gen={'speech_config':[{'voice':cfg['voice']}]}
    # Voice session (2027-01-01): the locked sampling settings ride EVERY
    # request, so each part is drawn from the same seeded session instead
    # of an independent random sample (the E38 part-seam voice shift).
    for k in ('seed','temperature'):
        if k in cfg:gen[k]=cfg[k]
    payload={'model':cfg['model'],'input':[{'type':'user_input','content':[content]}],
             'response_format':{'type':'audio','mime_type':'audio/wav'},
             'generation_config':gen}
    raw=send('https://generativelanguage.googleapis.com/v1beta/interactions',{'x-goog-api-key':key,'Content-Type':'application/json'},canonical(payload))
    try:
        doc=json.loads(raw);parts=[c for step in doc['steps'] if step.get('type')=='model_output' for c in step.get('content',[]) if c.get('type')=='audio']
        if len(parts)!=1:raise Blocked('Unsupported TTS audio-part count: '+str(len(parts))+'; expected exactly one; no selection, concatenation or automatic retry')
        data=base64.b64decode(parts[0]['data'],validate=True)
        pcm_wav_info(data)
        return data
    except Blocked as e:raise Blocked('TTS response was not a complete valid PCM WAV; '+str(e)) from None
    except (KeyError,TypeError,ValueError,AttributeError,wave.Error,EOFError):raise Blocked('TTS response was not a complete valid PCM WAV; no guessed header or resampling') from None

def _whisper_words(audio, model, endpoint, language, key, send, allowed, expected_sha=None, master_sha=None):
    """Shared OpenAI-compatible multipart transport and word-response parser."""
    p=Path(audio)
    if p.stat().st_size>=25_000_000:raise Blocked('Cloud ASR upload exceeds 25 MB; use local ASR or an explicit reviewed partitioning adapter')
    if p.suffix.lower() not in allowed:raise Blocked('Audio format is unsupported by this ASR adapter')
    audio_bytes=p.read_bytes()
    if len(audio_bytes)>=25_000_000:raise Blocked('Cloud ASR upload exceeds 25 MB; no request sent')
    if expected_sha is not None and (sha(audio_bytes)!=expected_sha or expected_sha==master_sha):
        raise Blocked('ASR derivative identity mismatch or master upload refused')
    boundary='audioflow-'+secrets.token_hex(20);parts=[]
    fields={'model':model,'response_format':'verbose_json','timestamp_granularities[]':'word'}
    if language!='auto':fields['language']=language
    for name,value in fields.items():
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode())
    mime={'.wav':'audio/wav','.flac':'audio/flac','.mp3':'audio/mpeg','.m4a':'audio/mp4','.mp4':'audio/mp4','.webm':'audio/webm'}.get(p.suffix.lower(),'audio/mpeg')
    parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="narration{p.suffix.lower()}"\r\nContent-Type: {mime}\r\n\r\n'.encode()+audio_bytes+b'\r\n')
    parts.append(f'--{boundary}--\r\n'.encode())
    raw=send(endpoint,{'Authorization':'Bearer '+key,'Content-Type':'multipart/form-data; boundary='+boundary},b''.join(parts))
    try:
        doc=json.loads(raw);words=doc['words']
        if not isinstance(words,list) or not words:raise ValueError()
        return [{'word':w['word'],'start':w['start'],'end':w['end']} for w in words]
    except (KeyError,TypeError,ValueError):raise Blocked('ASR response has no valid word timestamps; no text-only or segment interpolation fallback') from None

def openai_words(audio,cfg,language,key,send=request):
    if cfg.get('model')!='whisper-1':raise Blocked('This adapter requires whisper-1 word timestamps')
    source=Path(audio)
    if source.stat().st_size>=25_000_000:raise Blocked('Cloud ASR upload exceeds 25 MB; use local ASR or an explicit reviewed partitioning adapter')
    if source.suffix.lower() not in {'.mp3','.mp4','.mpeg','.mpga','.m4a','.wav','.webm'}:raise Blocked('Audio format is unsupported by this ASR adapter')
    import tempfile
    from .asr_audio import prepare
    with tempfile.TemporaryDirectory(prefix='openai-asr-') as temp:
        rec=prepare(source,Path(temp)/'audio')
        if len(rec['chunks'])!=1:raise Blocked('Cloud ASR exceeds the existing one-request cap; no request sent')
        c=rec['chunks'][0]
        return _whisper_words(c['path'],'whisper-1','https://api.openai.com/v1/audio/transcriptions',language,key,send,{'.flac'},c['sha256'],rec['master_sha256'])

def groq_words(derivative,cfg,language,key,send=request,*,master_sha256,derivative_sha256):
    if cfg.get('model')!='whisper-large-v3':raise Blocked('Groq adapter requires whisper-large-v3 word timestamps')
    if not all(isinstance(h,str) and re.fullmatch(r'[0-9a-f]{64}',h) for h in (master_sha256,derivative_sha256)):
        raise Blocked('ASR master and derivative SHA-256 bindings are required')
    return _whisper_words(derivative,'whisper-large-v3','https://api.groq.com/openai/v1/audio/transcriptions',language,key,send,{'.flac'},derivative_sha256,master_sha256)

def local_readiness(cfg,root):
    """Explicit offline capability check; no install, download, audio or provider use."""
    from .core import model_digest
    model=local(root,cfg.get('model_path'));before=model_digest(model)
    try:from faster_whisper import WhisperModel
    except ImportError:raise Blocked('Local alignment is not ready: faster-whisper is not installed; no synthesis request sent') from None
    try:
        engine=WhisperModel(str(model),device=cfg.get('device','cpu'),compute_type=cfg.get('compute_type','int8'),local_files_only=True)
        del engine
    except Exception:raise Blocked('Local alignment model/device cannot load offline; no synthesis request sent') from None
    if model_digest(model)!=before:raise Blocked('Local model changed during readiness check')
    import importlib.metadata
    try:version=importlib.metadata.version('faster-whisper')
    except importlib.metadata.PackageNotFoundError:version='UNAVAILABLE_METADATA'
    return {'status':'LOCAL_MODEL_LOAD_READY','provider':'faster_whisper_local','model_sha256':before,
            'package_version':version,'device':cfg.get('device','cpu'),'compute_type':cfg.get('compute_type','int8'),
            'network_used':False,'audio_transcribed':False,'alignment_accuracy':'NOT_TESTED'}

def local_words(audio,cfg,root,language):
    model=local(root,cfg.get('model_path'))
    if not model.is_dir():raise Blocked('Provide existing local ASR model files; automatic downloads are disabled')
    try:from faster_whisper import WhisperModel
    except ImportError:raise Blocked('Optional faster-whisper is not installed; install deliberately or choose another adapter') from None
    try:
        engine=WhisperModel(str(model),device=cfg.get('device','cpu'),compute_type=cfg.get('compute_type','int8'),local_files_only=True)
        segments,_=engine.transcribe(str(audio),language=None if language=='auto' else language,word_timestamps=True,vad_filter=False)
        return [{'word':w.word,'start':float(w.start),'end':float(w.end)} for s in segments for w in s.words]
    except Exception:raise Blocked('Local ASR failed; no download, model substitution or text-weight fallback') from None
