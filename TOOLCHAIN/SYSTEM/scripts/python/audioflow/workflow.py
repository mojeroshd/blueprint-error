"""One plan-bound workflow for import or TTS, immutable master, ASR and review proposals."""
from __future__ import annotations
import io, wave
from pathlib import Path
from .core import *
from . import providers

def script_stream_identity(project):
    """Join the actual synthesis stream to the ONE existing production parser."""
    adopted=channel_project(project)
    if adopted is None:return None
    ref=adopted.get('authoritative',{}).get('script')
    if not isinstance(ref,dict) or set(ref)!={'file','sha256'}:raise Blocked('Authoritative script binding required before narration planning')
    script=local(project['root'],ref['file'])
    if file_sha(script)!=ref['sha256']:raise Blocked('Authoritative script identity changed before synthesis')
    # Existing immutable master reuse is not a new duration-policy migration.
    if not local(project['workspace'],'audio-lock.json').is_file():
        from adaptive_duration import bound
        try:bound(script)
        except ValueError as exc:raise Blocked(str(exc))
    import importlib.util
    base=Path(__file__).resolve().parents[1]
    parser_path=base/'production/parse.py'
    if not parser_path.is_file():parser_path=base/'parse.py'
    spec=importlib.util.spec_from_file_location('audioflow_authoritative_parser',parser_path)
    parser=importlib.util.module_from_spec(spec);spec.loader.exec_module(parser)
    parsed=parser.read_script(script)
    if parsed.errors or not parsed.chunks:raise Blocked('Authoritative script cannot be parsed without errors')
    expected=[unit for _,_,chunk in parsed.chunks for unit in parser.spoken_units(chunk['text'])]
    actual=[unit for turn in tts_turns(project) for unit in parser.spoken_units(turn['text'])]
    if actual!=expected:raise Blocked('Actual synthesis stream differs from authoritative locked script; no request sent')
    lock=script.with_suffix('.text-lock.json')
    return {'file':ref['file'],'sha256':ref['sha256'],'spoken_sha256':parser.spoken_fingerprint(parsed),
            'text_lock_sha256':file_sha(lock) if lock.is_file() else None}

def restore_clearance(project,expected_sha256,evidence):
    """Operator documents quiescence; never authorizes retry or clears attempts."""
    if not isinstance(evidence,str) or not evidence.strip():raise Blocked('Actual process/quiescence evidence reference required')
    marker=local(project['workspace'],'resume-required.json')
    if not marker.is_file() or file_sha(marker)!=expected_sha256:raise Blocked('Exact current restore marker hash required')
    if local(project['workspace'],'run.lock').exists():raise Blocked('Inspect the current live/interrupted local lock first')
    record={'schema':'audioflow.restore-clearance.v1','marker_sha256':expected_sha256,'evidence':evidence,
            'decision':'LOCAL_PROCESS_QUIESCENCE_RECORDED_ONLY','retry_authorized':False}
    atomic_json(local(project['workspace'],'restore-clearances/'+expected_sha256+'.json'),record,replace=False)
    marker.unlink()
    return record

def make_plan(project,audio=None,max_requests=None):
    adopted=channel_project(project)  # Existing-audio/import and new synthesis share the pre-audio decision.
    duration_sha=None
    frozen_meta=read_json(local(project['workspace'],'audio-lock.json')) if local(project['workspace'],'audio-lock.json').is_file() else None
    if adopted is not None and (frozen_meta is None or frozen_meta.get('duration_plan_sha256')):
        from adaptive_duration import bound
        ref=adopted.get('authoritative',{}).get('script',{})
        if not ref.get('file'):raise Blocked('Authoritative script required for pre-audio duration decision')
        try:duration_sha=bound(local(project['root'],ref['file']))['plan_sha256']
        except ValueError as exc:raise Blocked(str(exc))
        if frozen_meta is not None and frozen_meta['duration_plan_sha256']!=duration_sha:raise Blocked('Pre-audio duration plan changed after master acquisition; preserve original plan and reassess actual clock, do not widen the budget')
    from .host import target_host
    diagnostic_host,production_profile=target_host(project)
    cfg=project['config'];align=cfg['alignment'];tts=cfg.get('tts',{})
    authority=script_stream_identity(project) if not audio else None
    profile=None
    import client_profile as CP
    try:
        if cfg.get('client_profile') is not None:profile=CP.bound(project['root'],cfg['client_profile'])
        enclosing=project['root']/'PROJECT.json'
        if enclosing.is_file():
            adopted=CP.read(enclosing)
            if adopted.get('channel_contract'):
                bound_profile=CP.bound(project['root'],adopted.get('client_profile'))
                if profile is not None and profile!=bound_profile:raise ValueError('Audio/client project profile mismatch')
                profile=bound_profile
        if profile is not None and not audio:
            CP.tts_preflight(tts,profile)
            if cfg.get('language')!=profile['audience']['language']:raise ValueError('Audio language must match bound client profile')
    except (ValueError,OSError,KeyError) as exc:raise Blocked(str(exc)) from None
    original=Path(audio) if audio else None
    audio_path=original.resolve() if original else None
    if audio_path and (not audio_path.is_file() or original.is_symlink()):raise Blocked('Existing master must be a regular local file')
    requests=[]
    frozen=None
    frozen_path=local(project['workspace'],'audio-lock.json')
    if not audio_path and frozen_path.exists():
        frozen=read_json(frozen_path)
        if frozen.get('origin')!='tts':raise Blocked('Existing imported master requires its explicit existing-audio route')
        if frozen.get('tts_sha256')!=fingerprint({'tts':tts,'stitch':cfg.get('stitch',{})}):
            raise Blocked('Voice/model/stitch settings changed after freezing; use an explicit new audio version')
        master=local(project['workspace'],frozen['file'])
        if file_sha(master)!=frozen.get('audio_sha256') or frozen.get('source_sha256')!=project['source_sha256']:
            raise Blocked('Frozen master/source changed before planning')
        if align['provider']=='openai_whisper' and master.stat().st_size>25_000_000:
            raise Blocked('Frozen master exceeds cloud ASR input limit; select prepared local ASR before any external request')
    if not audio_path and not frozen and align['provider']=='openai_whisper':
        raise Blocked('Unbounded new TTS cannot preflight the 25 MB cloud ASR limit; select prepared local ASR, or explicitly acquire a master separately and inspect its exact size before choosing cloud ASR. No synthesis request sent.')
    if not audio_path and adopted is not None and not tts.get('synthesis_enabled'):
        # Channel policy can explicitly disable synthesis; never fall back automatically.
        try:
            import workflow_state
            enabled=bool(workflow_state.policy().get('synthesis_enabled'))
        except (ImportError,ValueError,OSError):enabled=False
        if not enabled:raise Blocked('Gemini synthesis is disabled for this channel. Use python run.py audio owner-export / owner-intake, or set tts.synthesis_enabled=true explicitly. No request sent.')
    if not audio_path:
        # v2.12 item 6 (Decision 4): the request ceiling is a
        # parameter. The default keeps this route's standing
        # consent model (an approved plan covers at most two
        # normal requests); a caller carrying a stricter era
        # bound — the front route passes the episode ceiling
        # (1 for a current-era project) — closes the allowance
        # to that bound here, before any request is planned.
        if max_requests is None:
            if len(tts_turns(project)) > 2:raise Blocked('At most two normal synthesis requests per approved plan; a third requires a separately scoped decision, not this route')
        elif len(tts_turns(project)) > max_requests:raise Blocked('At most '+str(max_requests)+' normal synthesis requests per approved plan under the ceiling this route was given; a further request requires a separately scoped decision, not this route')
        providers.validate_tts_config(tts)
        if any(len(s['text'])>tts['max_characters_per_request'] for s in tts_turns(project)):raise Blocked('A source turn exceeds the explicitly configured TTS limit')
        requests.append({'operation':'synthesis','provider':'gemini_interactions_tts','destination':'generativelanguage.googleapis.com','maximum_requests':len(tts_turns(project)),'text_characters':sum(len(s['text']) for s in tts_turns(project)),'model':tts['model'],'voice':tts['voice'],'secret_env_name':tts['api_key_env']})
    groq_plan=None
    if align['provider']=='groq_whisper':
        from . import groq_acquisition as GA
        gcfg={k:v for k,v in align.items() if k!='max_requests'}
        candidate=audio_path or (local(project['workspace'],frozen['file']) if frozen else None)
        if candidate:
            groq_plan=GA.plan(candidate,gcfg,cfg['language'],fps=cfg['fps'])
            requests.extend(groq_plan['external_requests'])
            if align.get('max_requests') is not None and len(groq_plan['derivative']['chunks'])>align['max_requests']:
                raise Blocked('ASR chunks exceed the explicit request cap; no request sent')
        else:
            cap=align.get('max_requests')
            if type(cap) is not int or cap<1:raise Blocked('Select an explicit ASR request cap before new synthesis; no request sent')
            requests.append({'operation':'word_ASR','provider':'groq_whisper','destination':'api.groq.com','maximum_requests':cap,'model':'whisper-large-v3','secret_env_name':align['api_key_env'],'data':'lossless 16 kHz mono ASR derivative only'})
    elif align['provider']=='openai_whisper':
        if not align.get('api_key_env'):raise Blocked('ASR secret env name required')
        if audio_path and audio_path.stat().st_size>25_000_000:raise Blocked('Cloud ASR has a 25 MB input limit')
        requests.append({'operation':'word_ASR','provider':'openai_whisper','destination':'api.openai.com','maximum_requests':1,'model':'whisper-1','secret_env_name':align['api_key_env']})
    elif align['provider']=='faster_whisper_local':
        model=local(project['root'],align.get('model_path'))
        if not model.is_dir():raise Blocked('Local model directory is required; no automatic download')
    elif align['provider']=='words_import':
        if not audio_path:raise Blocked('Word import requires an existing master; select actual local/cloud ASR for new synthesis')
        wordpath=local(project['root'],align.get('words_file'))
        if not wordpath.is_file():raise Blocked('Provide a hash-bound word timestamp file before planning this import route')
    inputs=alignment_inputs(project)
    plan={'schema_version':'audioflow.plan.v1','project_id':cfg['project_id'],'mode':'existing_audio' if audio_path else 'synthesize',
          'production_profile':production_profile,'diagnostic_host':str(diagnostic_host.relative_to(project['root'])) if diagnostic_host else None,
          'config_sha256':project['config_sha256'],'source_sha256':project['source_sha256'],'authoritative_script':authority,
          'client_profile_sha256':fingerprint(profile) if profile is not None else None,
          'input_audio_sha256':file_sha(audio_path) if audio_path else None,**inputs,'language':cfg['language'],'fps':cfg['fps'],
          'external_requests':requests,'alignment_provider':align['provider'],'cost':'Provider billing applies; no price is guessed. Explicit command authorizes up to the listed requests. Cache reuse may lower actual requests.',
          'local_optional_dependencies':'ffprobe for non-WAV; installed faster-whisper + local model only when selected',
          'automatic_retry':False,'automatic_audio_retiming':False,'automatic_production_approval':False,'publish_ready':False}
    if groq_plan is not None:plan['groq_asr_plan']=groq_plan
    if duration_sha is not None:plan['duration_plan_sha256']=duration_sha
    plan['consent_sha256']=fingerprint(plan);return plan

def assert_unlocked(project):
    if local(project['workspace'],'resume-required.json').exists():raise Blocked('RESTORE_RECONCILIATION_REQUIRED: record local quiescence; request journals remain binding')
    path=local(project['workspace'],'run.lock')
    try:
        path.parent.mkdir(parents=True,exist_ok=True);fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
    except FileExistsError:raise Blocked('Another/interrupted run holds the workspace lock. Inspect it before manual recovery.') from None
    return path

def lock_master(project,raw,suffix,origin):
    work=project['workspace'];hash_=sha(raw);name='master'+suffix.lower()
    if not re.fullmatch(r'\.[a-z0-9]{1,8}',suffix.lower()):raise Blocked('Invalid master file suffix')
    lockpath=local(work,'audio-lock.json')
    if lockpath.exists():
        lock=read_json(lockpath);audio=local(work,lock['file'])
        if lock['audio_sha256']!=hash_ or file_sha(audio)!=hash_ or lock['source_sha256']!=project['source_sha256']:raise Blocked('Frozen master or locked transcript changed; create a new workspace/version explicitly')
        if lock['origin']=='tts' and lock.get('tts_sha256')!=fingerprint({'tts':project['config'].get('tts',{}),'stitch':project['config'].get('stitch',{})}):raise Blocked('Voice/model/stitch settings changed after freezing the master; create a new audio version')
        meta=probe_audio(audio)
        if any(lock.get(k)!=v for k,v in meta.items()):raise Blocked('Frozen audio metadata differs from complete audio; no automatic repair')
        return lock,audio
    audio=local(work,name)
    if audio.exists():raise Blocked('Untracked master exists; refusing adoption')
    atomic_bytes(audio,raw,replace=False)
    try:meta=probe_audio(audio)
    except Exception:
        audio.unlink();raise
    lock={'schema_version':'audioflow.master.v1','file':name,'audio_sha256':hash_,'source_sha256':project['source_sha256'],'origin':origin,'tts_sha256':fingerprint({'tts':project['config'].get('tts',{}),'stitch':project['config'].get('stitch',{})}) if origin=='tts' else None,**meta}
    if project.get('_duration_plan_sha256') is not None:lock['duration_plan_sha256']=project['_duration_plan_sha256']
    atomic_json(lockpath,lock,replace=False);return lock,audio

def synthesis_identity(project):
    """Logical narration identity: no config path, session, env alias, or turn grouping.
    Dispatch/consent hashes remain exact and separate. Workspace is the boundary;
    this is replay protection, not a global account ledger or a fuzzy text match.
    """
    stream='\n\n'.join(s['narration'] for s in project['spans'])
    return fingerprint({'schema':'audioflow.narration.v1','text':stream})

def synthesis_journals(work):
    folder=local(work,'request-attempts')
    if not folder.exists():return []
    rows=[]
    for path in sorted(folder.glob('*.json')):
        path=local(work,path.relative_to(work).as_posix())
        row=read_json(path)
        if not isinstance(row,dict):raise Blocked('Unrecognized request journal object')
        if row.get('schema')!='audioflow.attempt.v1':raise Blocked('Unrecognized request journal; reconcile before synthesis')
        if row.get('operation')=='synthesis':
            if row.get('status') not in ('CACHED','RECONCILIATION_REQUIRED','RETRY_AUTHORIZED'):raise Blocked('Unrecognized synthesis attempt status')
            rows.append((path,row))
    return rows

def check_synthesis_replay(work, acquisition, identities, dispatch_bindings):
    # Check the whole acquisition BEFORE any turn, even a formerly cached first turn.
    for path,row in synthesis_journals(work):
        identity=row.get('logical_identity')
        if identity is None:
            if row['status']=='RETRY_AUTHORIZED' and row.get('binding') in dispatch_bindings:continue
            if row['status']!='CACHED':raise Blocked('RECONCILIATION_REQUIRED: legacy synthesis attempt has no logical identity; preserve it and resolve explicitly, never infer a new authorization')
            continue
        if not isinstance(identity,dict) or set(identity)!=set(('acquisition','turn')) or not all(isinstance(x,str) and len(x)==64 for x in identity.values()):raise Blocked('Invalid synthesis logical identity')
        if identity['acquisition']==acquisition:
            if row['status']=='RECONCILIATION_REQUIRED':raise Blocked('RECONCILIATION_REQUIRED: unresolved logical narration acquisition; changing dispatch configuration is not retry consent')
            if row['status']=='RETRY_AUTHORIZED' and identity not in identities:raise Blocked('Retry authorization belongs to a different original turn; do not regroup unresolved narration')

def asr_journals(work):
    folder=local(work,'request-attempts')
    if not folder.exists():return []
    rows=[]
    for path in sorted(folder.glob('*.json')):
        path=local(work,path.relative_to(work).as_posix());row=read_json(path)
        if not isinstance(row,dict) or row.get('schema')!='audioflow.attempt.v1':raise Blocked('Unrecognized request journal; reconcile before ASR')
        if row.get('operation')!='word_ASR':continue
        if row.get('status') not in ('CACHED','RECONCILIATION_REQUIRED','RETRY_AUTHORIZED'):raise Blocked('Unrecognized ASR attempt status')
        identity=row.get('logical_identity')
        if identity is not None and (not isinstance(identity,dict) or set(identity)!={'acquisition','semantics'} or not all(isinstance(x,str) and re.fullmatch(r'[0-9a-f]{64}',x) for x in identity.values())):raise Blocked('Invalid ASR logical identity')
        rows.append((path,row))
    return rows

def check_asr_replay(work, identity, dispatch_binding):
    # Runs under the workspace lock, before even a completed-cache lookup.
    for path,row in asr_journals(work):
        previous=row.get('logical_identity')
        if previous is None:
            if row['status']=='RETRY_AUTHORIZED' and row.get('binding')==dispatch_binding:continue
            if row['status']!='CACHED':raise Blocked('RECONCILIATION_REQUIRED: legacy ASR attempt has no logical identity; reconcile and restore its exact original configuration')
        elif previous['acquisition']==identity['acquisition']:
            if row['status']=='RECONCILIATION_REQUIRED':raise Blocked('RECONCILIATION_REQUIRED: unresolved ASR acquisition for this frozen master; configuration changes are not retry consent')
            if row['status']=='RETRY_AUTHORIZED' and previous!=identity:raise Blocked('RECONCILIATION_REQUIRED: restore original ASR semantics to consume the authorized retry')

def guarded_transport(work, binding, operation, send, logical_identity=None, scope_context=None, capture_response=None):
    """Journal/fsync before transport. Logical identity survives dispatch-only edits.
    An explicit hash-bound reconciliation can reuse its ORIGINAL journal exactly
    once; current dispatch binding is also recorded, never substituted for consent.
    """
    if local(work,'resume-required.json').exists():raise Blocked('RESTORE_RECONCILIATION_REQUIRED before any request boundary')
    path=local(work,'request-attempts/'+fingerprint({'binding':binding,'operation':operation})+'.json')
    original_binding=binding
    if logical_identity is not None:
        journals=asr_journals(work) if operation=='word_ASR' else synthesis_journals(work)
        matches=[(p,r) for p,r in journals if r.get('logical_identity')==logical_identity]
        if len(matches)>1:raise Blocked('Multiple journals for one logical turn; explicit reconciliation required')
        if matches:path,state=matches[0];original_binding=state['binding']
    state={'schema':'audioflow.attempt.v1','binding':original_binding,'operation':operation,'status':'NOT_SENT','attempts':[]}
    if logical_identity is not None:state['logical_identity']=logical_identity
    if path.exists():
        state=read_json(path)
        if state.get('binding')!=original_binding or state.get('operation')!=operation or state.get('schema')!='audioflow.attempt.v1':raise Blocked('Request attempt identity mismatch')
        if logical_identity is not None and state.get('logical_identity')!=logical_identity:
            if state.get('logical_identity') is None and original_binding==binding and state.get('status')=='RETRY_AUTHORIZED':state['logical_identity']=logical_identity
            else:raise Blocked('Logical request attempt identity mismatch')
        if state.get('status')!='RETRY_AUTHORIZED':raise Blocked('RECONCILIATION_REQUIRED: prior request may have been charged; inspect request-attempts before replay')
    import scoped_requests as accounting
    if scope_context is not None and operation!='synthesis':raise Blocked('Observation scope permits synthesis only')
    def transport(url,headers,body):
        if scope_context is not None and url!='https://generativelanguage.googleapis.com/v1beta/interactions':raise Blocked('Observation destination differs from exact approved TTS route')
        if state['status'] not in ('NOT_SENT','RETRY_AUTHORIZED'):raise Blocked('One external request per attempt; no automatic retry')
        def persist():
            atomic_json(path,state)
            with path.open('rb') as journal:os.fsync(journal.fileno())
            directory=os.open(path.parent,os.O_RDONLY)
            try:os.fsync(directory)
            finally:os.close(directory)
        def prepare():
            state['attempts'].append({'number':len(state['attempts'])+1,'status':'RECONCILIATION_REQUIRED','dispatch_binding':binding,'http_status':None})
            state['status']='RECONCILIATION_REQUIRED'
            persist()
        def record_status(code):
            attempt=state['attempts'][-1]
            if attempt['http_status'] is not None and attempt['http_status']!=code:
                raise Blocked('Conflicting HTTP statuses for one request; reconcile explicitly')
            if attempt['http_status'] is None:
                attempt['http_status']=code
                persist()
        request_id=fingerprint(logical_identity if logical_identity is not None else {'binding':original_binding,'operation':operation})
        try:
            with providers.capture_http_status(record_status):
                raw=accounting.dispatch(scope_context,request_id,path,prepare,lambda:send(url,headers,body))
            if capture_response is not None:capture_response(raw,dict(state['attempts'][-1]))
            return raw
        except providers.ProviderHTTPFailure as exc:
            if state['attempts'][-1]['http_status'] is None:record_status(exc.code)
            # Authentication/authorization rejection before processing is recorded
            # as no cost, but does not authorize a retry or release this attempt.
            token=headers.get('Authorization','').removeprefix('Bearer ')
            if exc.code in (401,403) and not (token and token in exc.provider_message):
                state['attempts'][-1]['provider_error_verbatim']=exc.provider_message
                state['attempts'][-1]['reconciliation']='NOT_PROCESSED_NO_COST'
                atomic_json(path,state)
            if capture_response is not None:capture_response(exc.provider_message.encode('utf-8'),dict(state['attempts'][-1]))
            raise
    def commit():
        if state['status']!='RECONCILIATION_REQUIRED':raise Blocked('External request was not journaled')
        state['status']='CACHED';state['attempts'][-1]['status']='CACHED';atomic_json(path,state)
        if scope_context is not None:
            request_id=fingerprint(logical_identity if logical_identity is not None else {'binding':original_binding,'operation':operation})
            accounting.complete(scope_context,request_id,path)
    return transport,commit

def reconcile_request(project, attempt_file, expected_sha256, decision, evidence):
    """Explicit, hash-bound resolution; never called by run/resume automatically."""
    if decision not in ('NOT_CHARGED_RETRY','CHARGED_RETRY_AUTHORIZED'):raise Blocked('Explicit bounded retry decision required')
    if not isinstance(evidence,str) or not evidence.strip():raise Blocked('Reconciliation evidence reference required; do not include secrets')
    lock=assert_unlocked(project)
    try:
        path=local(project['workspace'],attempt_file)
        if path.parent!=local(project['workspace'],'request-attempts') or file_sha(path)!=expected_sha256:raise Blocked('Exact current attempt hash/path required')
        row=read_json(path)
        if row.get('schema')!='audioflow.attempt.v1' or row.get('status')!='RECONCILIATION_REQUIRED':raise Blocked('Only an ambiguous request can be reconciled')
        row.setdefault('reconciliations',[]).append({'attempt':len(row['attempts']),'decision':decision,'evidence':evidence,'prior_sha256':expected_sha256})
        row['status']='RETRY_AUTHORIZED';atomic_json(path,row)
        return {'status':'ONE_RETRY_AUTHORIZED','attempt_file':attempt_file,'publish_ready':False}
    finally:lock.unlink(missing_ok=True)

def tts_delivery_text(project,text):
    """The text sent to the TTS provider for one locked turn
    (Phase 2 section 5). The locked text keeps its exact
    digits/spelling and stays the cache/journal identity;
    only the request text is converted, through
    audioflow.spoken with the channel AUDIO_ALIASES.json plus
    the project's own (project wins). Quotation marks and
    pause tags pass through. Refuses before any request on a
    blocking pronounceability finding or an unresolved
    spoken form."""
    import pronounceability_lint as lint
    from . import spoken
    _report,blocking=lint.pre_dispatch_check(text)
    if blocking:raise Blocked('Pronounceability pre-dispatch check blocks synthesis; rewrite before lock or declare the key figure: '+lint.describe_blocking(blocking))
    docs=[]
    own=Path(project['root'])/'AUDIO_ALIASES.json'
    if own.is_file():docs.append(read_json(own))
    delivery=spoken.tts_delivery(text,spoken.channel_aliases(*docs))
    if delivery['unknown']:raise Blocked('Unresolved spoken forms for TTS; resolve once in AUDIO_ALIASES.json: '+', '.join(repr(u['original']) for u in delivery['unknown'][:5]))
    return delivery['text']

def synthesize(project,secrets,send,max_requests=None):
    # v2.12 item 6 (Decision 4): the ceiling parameter, as in
    # make_plan — default two (the standing consent model);
    # the front route passes its era bound (1 current-era).
    if max_requests is None:
        if len(tts_turns(project)) > 2:raise Blocked('At most two normal synthesis requests; no request sent')
    elif len(tts_turns(project)) > max_requests:raise Blocked('At most '+str(max_requests)+' normal synthesis requests under the ceiling this route was given; no request sent')
    script_stream_identity(project)
    if local(project['workspace'],'resume-required.json').exists():raise Blocked('RESTORE_RECONCILIATION_REQUIRED before acquisition')
    cfg=project['config']['tts'];work=project['workspace']
    import scoped_requests as accounting
    scope_context=project.get('_observation_context')
    accounting.validate_context(scope_context)
    accounting.check_clear(scope_context)
    acquisition=synthesis_identity(project)
    identities=[{'acquisition':acquisition,'turn':fingerprint({'index':i,'text':t['text']})} for i,t in enumerate(tts_turns(project))]
    check_synthesis_replay(work,acquisition,identities,[fingerprint({'id':t['turn_id'],'text':t['text'],'tts':cfg}) for t in tts_turns(project)])
    # Only an env-name alias is dispatch-only. Voice/model/style and all other
    # configuration stay in cache semantics; do not guess equivalence.
    render_identity=fingerprint({k:v for k,v in cfg.items() if k!='api_key_env'})
    binding=fingerprint({'source':project['source_sha256'],'tts':cfg});folder=local(work,'tts-cache/'+binding)
    # Reuse only validated exact semantic caches written with logical metadata.
    # Legacy caches stay usable at their original exact dispatch identity only.
    cached={}
    cache_root=local(work,'tts-cache')
    if cache_root.exists():
        for meta in sorted(cache_root.glob('*/*.json')):
            meta=local(work,meta.relative_to(work).as_posix())
            row=read_json(meta)
            if not isinstance(row,dict):raise Blocked('Invalid TTS cache metadata object')
            identity=row.get('logical_identity')
            if identity in identities and row.get('render_identity')==render_identity:
                wav=local(work,meta.with_suffix('.wav').relative_to(work).as_posix())
                if not wav.exists() or row.get('audio_sha256')!=file_sha(wav):raise Blocked('Logical TTS cache is incomplete or corrupt; no replacement request')
                pcm_wav_info(wav.read_bytes())
                key=identities.index(identity)
                if key in cached and cached[key].read_bytes()!=wav.read_bytes():raise Blocked('Conflicting logical TTS caches; no automatic selection')
                cached[key]=wav
    # Local capability is exercised BEFORE the first new request, not by inert plan/status.
    missing=False
    for i,turn in enumerate(tts_turns(project)):
        wav=local(folder,f'{i:06d}.wav');meta=local(folder,f'{i:06d}.json')
        if wav.exists()!=meta.exists():raise Blocked('Incomplete TTS cache; reconcile before new acquisition')
        if wav.exists():
            row=read_json(meta);expected=fingerprint({'id':turn['turn_id'],'text':turn['text'],'tts':cfg})
            if row.get('binding')!=expected or row.get('audio_sha256')!=file_sha(wav):raise Blocked('TTS cache identity mismatch')
        else:missing = missing or i not in cached
    # Pre-dispatch text checks for every turn that needs a new
    # request, before the first request (no partial dispatch).
    # shortcut: the TTS cache identity binds the locked text, not the spoken delivery text, so an AUDIO_ALIASES edit does not re-synthesize an already-cached turn, upgrade trigger: an alias change that must alter audio already in a project's tts-cache
    deliveries={}
    for i,turn in enumerate(tts_turns(project)):
        if not local(folder,f'{i:06d}.wav').exists() and i not in cached:
            deliveries[i]=tts_delivery_text(project,turn['text'])
    if missing and project['config']['alignment']['provider']=='faster_whisper_local':
        providers.local_readiness(project['config']['alignment'],project['root'])
    folder.mkdir(parents=True,exist_ok=True);blobs=[]
    for i,s in enumerate(tts_turns(project)):
        wav=local(folder,f'{i:06d}.wav');meta=local(folder,f'{i:06d}.json')
        expected=fingerprint({'id':s['turn_id'],'text':s['text'],'tts':cfg})
        if wav.exists() or meta.exists():
            if not wav.exists() or not meta.exists():raise Blocked('Incomplete TTS cache; inspect before rerunning a paid request')
            row=read_json(meta)
            if row.get('binding')!=expected or row.get('audio_sha256')!=file_sha(wav):raise Blocked('TTS cache identity mismatch; refusing paid replacement')
            raw=wav.read_bytes()
        elif i in cached:
            raw=cached[i].read_bytes()
        else:
            transport,commit=guarded_transport(work,expected,'synthesis',send,logical_identity=identities[i],scope_context=scope_context)
            raw=providers.gemini_tts(deliveries[i],cfg,secrets[cfg['api_key_env']],transport)
            pcm_wav_info(raw)
            atomic_bytes(wav,raw,replace=False);atomic_json(meta,{'binding':expected,'audio_sha256':sha(raw),'logical_identity':identities[i],'render_identity':render_identity},replace=False)
            commit()
        pcm_wav_info(raw)  # Recheck cached as well as fresh provider bytes.
        blobs.append(raw)
    gap=project['config'].get('stitch',{}).get('gap_ms',0)
    if not isinstance(gap,int) or isinstance(gap,bool) or not 0<=gap<=10000:raise Blocked('Explicit stitch gap must be integer milliseconds')
    output=io.BytesIO();fmt=None;chunks=[];frame=0
    with wave.open(output,'wb') as writer:
        for i,raw in enumerate(blobs):
            with wave.open(io.BytesIO(raw),'rb') as reader:
                now=(reader.getnchannels(),reader.getsampwidth(),reader.getframerate())
                if fmt is None:fmt=now;writer.setnchannels(fmt[0]);writer.setsampwidth(fmt[1]);writer.setframerate(fmt[2])
                if fmt!=now:raise Blocked('TTS chunks have different PCM formats; no implicit resampling')
                if i:
                    silence=round(fmt[2]*gap/1000);neutral=b'\x80' if fmt[1]==1 else b'\x00'*fmt[1]
                    writer.writeframes(neutral*(silence*fmt[0]));frame+=silence
                start=frame;writer.writeframes(reader.readframes(reader.getnframes()));frame+=reader.getnframes()
                chunks.append({'span_ids':tts_turns(project)[i]['span_ids'],'start_sample':start,'end_sample':frame})
    return output.getvalue(),{'gap_ms':gap,'crossfade_ms':0,'speed_change':False,'chunks':chunks}

def run(project,audio=None,env_file=None,confirm=None,send=None,max_requests=None):
    adopted=channel_project(project)
    # Channel research is a channel dependency, not a generic AudioFlow dependency.
    # Provisional episode work still cannot acquire narration before research.
    if adopted is not None or (project['root']/'OFFLINE_AUTHORING.json').exists():
        from research_stage import require_project_ready
        try:require_project_ready(project['root'])
        except ValueError as exc:raise Blocked(str(exc))
    if not audio and adopted is not None:
        if adopted.get('channel_contract'):
            import channel_contract
            result=channel_contract.inspect(project['root'],'before-audio')
            if result['errors']:raise Blocked('Checkpoint B source/text review required before synthesis: '+'; '.join(result['errors']))
            from script_locks import text_lock
            script=local(project['root'],adopted['authoritative']['script']['file'])
            identity=script_stream_identity(project)
            text_lock(script,identity['spoken_sha256'])
    # Stage gate (owner decision, 2026-11-19): voice acquisition for a
    # state-managed episode requires the recorded Text Lock stage, intact.
    from episode_state import enforce_near
    try:enforce_near([project['root']],'voice')
    except ValueError as exc:raise Blocked(str(exc))
    plan=make_plan(project,audio,max_requests=max_requests)
    if confirm!=plan['consent_sha256']:raise Blocked('Explicit current plan consent hash is required before executing; input/settings changes invalidate it')
    import scoped_requests as accounting
    observation_context=accounting.context(project,plan)
    project={**project,'_observation_context':observation_context}
    if plan.get('duration_plan_sha256') is not None:project['_duration_plan_sha256']=plan['duration_plan_sha256']
    if env_file:
        env_path=Path(env_file).resolve()
        if env_path.is_relative_to(project['workspace'].resolve()):raise Blocked('Keep private env outside the artifact workspace')
    names={r['secret_env_name'] for r in plan['external_requests'] if not (r['operation']=='synthesis' and local(project['workspace'],'audio-lock.json').exists())};private=read_private_env(env_file,names)
    lockfile=assert_unlocked(project)
    try:
        work=project['workspace'];existing=local(work,'audio-lock.json')
        if plan.get('duration_plan_sha256') is not None:
            from adaptive_duration import freeze_plan
            adopted=channel_project(project)
            freeze_plan(local(project['root'],adopted['authoritative']['script']['file']),work,plan['duration_plan_sha256'])
        if audio:
            raw=Path(audio).read_bytes()
            if sha(raw)!=plan['input_audio_sha256']:raise Blocked('Input audio changed after plan consent')
            lock,master=lock_master(project,raw,Path(audio).suffix,'imported')
        elif existing.exists():
            old=read_json(existing)
            if old['origin']!='tts':raise Blocked('Workspace contains imported audio; use the existing-audio route or a new workspace, not an implicit TTS replacement')
            old_audio=local(work,old['file']);lock,master=lock_master(project,old_audio.read_bytes(),old_audio.suffix,'tts')
        else:
            if alignment_inputs(project)!={k:plan[k] for k in ('imported_words_sha256','local_model_sha256')}:raise Blocked('Alignment inputs changed before acquisition')
            raw,stitch=synthesize(project,private,send or providers.request,max_requests=max_requests);lock,master=lock_master(project,raw,'.wav','tts');atomic_json(local(work,'stitch-record.json'),stitch,replace=False)
        if lock.get('duration_plan_sha256') is not None:
            from adaptive_duration import measured
            adopted=channel_project(project)
            script=local(project['root'],adopted['authoritative']['script']['file'])
            try:measured(script,lock['duration_seconds'],lock['audio_sha256'])
            except ValueError as exc:raise Blocked(str(exc))
        return process_master(project,plan,lock,master,private,send)
    finally:
        lockfile.unlink(missing_ok=True)


def process_master(project,plan,lock,master,private,send=None):
    """Shared ASR/cache, exact comparison and proposal core.

    Callers acquire/freeze a master and bind inputs first. This function does not
    authorize research, requests, production acceptance or publication. The
    production caller keeps all existing gates; the technical caller is local-only.
    """
    work=project['workspace']
    cfg=project['config'];adapter=cfg['alignment'];inputs={k:plan[k] for k in ['imported_words_sha256','local_model_sha256']}
    if alignment_inputs(project)!=inputs:raise Blocked('Alignment input identity changed after plan consent')
    cache_key={'audio':lock['audio_sha256'],'alignment':adapter,'language':cfg['language'],'imported_words_sha256':inputs['imported_words_sha256']}
    # Preserve unaffected cloud/import cache keys: fixing local provenance must not force paid retranscription.
    if inputs['local_model_sha256'] is not None:cache_key['local_model_sha256']=inputs['local_model_sha256']
    dispatch_binding=fingerprint(cache_key)
    if adapter['provider'] in {'openai_whisper','groq_whisper'}:
        cache_key['alignment']={k:v for k,v in adapter.items() if k!='api_key_env'}
    binding=fingerprint(cache_key)
    identity={'acquisition':fingerprint({'operation':'word_ASR','audio_sha256':lock['audio_sha256']}),'semantics':binding}
    if adapter['provider']=='openai_whisper':check_asr_replay(work,identity,dispatch_binding)
    cache=local(work,'asr-cache/'+binding+'.json')
    if adapter['provider']=='groq_whisper' and cache.exists():
        for _,row in asr_journals(work):
            prior=row.get('logical_identity')
            if row['status']!='CACHED' and (prior is None or prior['acquisition']==identity['acquisition']):
                raise Blocked('RECONCILIATION_REQUIRED before reusing a completed ASR cache')
    # Pre-repair caches are safe only at their original exact dispatch key.
    if adapter['provider']=='openai_whisper' and not cache.exists():
        legacy=local(work,'asr-cache/'+dispatch_binding+'.json')
        if legacy.exists():cache=legacy
    if cache.exists():
        observed=read_json(cache)
        if observed.get('audio_sha256')!=lock['audio_sha256'] or observed.get('binding')!=cache.stem:raise Blocked('ASR cache binding mismatch')
        words=observed['words']
        if fingerprint(words)!=observed.get('words_sha256'):raise Blocked('ASR cache word identity mismatch')
    else:
        if adapter['provider']=='words_import':
            wordpath=local(project['root'],adapter.get('words_file'))
            if file_sha(wordpath)!=plan['imported_words_sha256']:raise Blocked('Imported words changed after plan consent')
            doc=read_json(wordpath)
            if not isinstance(doc,dict) or doc.get('audio_sha256')!=lock['audio_sha256']:raise Blocked('Imported word file must bind to this exact master SHA-256')
            words=doc.get('words')
        elif adapter['provider']=='openai_whisper':
            transport,commit=guarded_transport(work,dispatch_binding,'word_ASR',send or providers.request,logical_identity=identity)
            words=providers.openai_words(master,adapter,cfg['language'],private[adapter['api_key_env']],transport)
        elif adapter['provider']=='groq_whisper':
            from . import groq_acquisition as GA
            gcfg={k:v for k,v in adapter.items() if k!='max_requests'}
            gplan=GA.plan(master,gcfg,cfg['language'],fps=cfg['fps'])
            if plan.get('groq_asr_plan') is not None and plan['groq_asr_plan']!=gplan:raise Blocked('ASR derivative changed after plan consent')
            cap=next(r['maximum_requests'] for r in plan['external_requests'] if r['operation']=='word_ASR' and r['provider']=='groq_whisper')
            if len(gplan['derivative']['chunks'])>cap:raise Blocked('ASR chunks exceed the consented request cap; no request sent')
            acquired=GA._acquire_locked(master,gcfg,cfg['language'],work,gplan['consent_sha256'],private[adapter['api_key_env']],fps=cfg['fps'],send=send)
            words=acquired['words']
        else:words=providers.local_words(master,adapter,project['root'],cfg['language'])
        if alignment_inputs(project)!=inputs:raise Blocked('Alignment input identity changed during acquisition; no proposal or reusable cache accepted')
        validate_words(words,lock['duration_seconds'],allow_numeric_fragments=cfg.get('comparison_mode')=='token_decimal_v1')
        observed={'alignment_inputs':inputs,**({'asr_derivative':acquired['asr_derivative']} if adapter['provider']=='groq_whisper' else {}),'binding':binding,'audio_sha256':lock['audio_sha256'],'words_sha256':fingerprint(words),'words':words,'provider':adapter['provider'],'alignment_status':'UNVERIFIED','provider_origin_authenticity':'Code records the selected acquisition path, not independent speech review'}
        atomic_json(cache,observed,replace=False)
        if adapter['provider']=='openai_whisper':commit()
    if alignment_inputs(project)!=inputs:raise Blocked('Alignment inputs changed; cached proposal cannot be reused')
    if 'alignment_inputs' in observed and observed['alignment_inputs']!=inputs:raise Blocked('Cached alignment provenance differs from current inputs')
    observed={**observed,'alignment_inputs':inputs}  # Upgrade proposal metadata without rewriting/recharging valid old cloud/import caches.
    # ASR is bound to the frozen master; aliases only affect comparison, never original text/audio.
    timed,cues=align_exact(project['spans'],words,lock['duration_seconds'],cfg.get('comparison_aliases',{}),cfg['fps'],cfg.get('cues',[]),comparison_mode=cfg.get('comparison_mode','legacy'))
    mode='imported' if lock['origin']=='imported' or plan.get('production_profile')=='authored-explanatory-svg@1' else 'master'
    timing={'schema_version':'1.0','run_key':cfg.get('run_key'),'fps':cfg['fps'],'estimated':True,'alignment_status':'UNVERIFIED','production_ready':False,
            'audio':{'mode':mode,'origin':lock['origin'],'file':'audio/'+lock['file'],'duration_seconds':lock['duration_seconds'],'sha256':lock['audio_sha256'],**({'duration_plan_sha256':lock['duration_plan_sha256']} if lock.get('duration_plan_sha256') else {})},'spans':timed,'notes':'AudioFlow acoustic word mapping; strict source comparison. No interpolation. Human/independent audio and media review still required.'}
    cue_payload={'fps':cfg['fps'],'audio_sha256':lock['audio_sha256'],'cues':cues,'alignment_status':'UNVERIFIED'}
    record={'alignment_inputs':inputs,'timing_sha256':fingerprint(timing),'cues_sha256':fingerprint(cue_payload),'schema_version':'audioflow.result.v1','project_id':cfg['project_id'],'config_sha256':project['config_sha256'],'source_sha256':project['source_sha256'],
      'client_profile_sha256':plan.get('client_profile_sha256'),'audio_sha256':lock['audio_sha256'],'words_sha256':fingerprint(words),'plan_sha256':plan.get('consent_sha256',plan.get('technical_input_sha256')),'alignment_provider':adapter['provider'],'alignment_status':'UNVERIFIED','production_ready':False,'publish_ready':False,'independent_review':'NOT_PERFORMED','source_text_coverage':'exact after recorded project comparison aliases; not proof of audible correctness'}
    comparison=None
    if cfg.get('comparison_mode')=='token_decimal_v1':
        from .comparison import comparison_record
        comparison=comparison_record(project['spans'],words,cfg.get('comparison_aliases',{}))
        record['comparison_sha256']=fingerprint(comparison)
        record['source_text_coverage']='exact token_decimal_v1 comparison with original token/time provenance; not audible verification'
    # Each result is versioned by source/config/audio/words; old results are never silently replaced.
    result=local(work,'proposals/'+fingerprint(record)[:24]);result.mkdir(parents=True,exist_ok=True)
    payloads={'timing.proposed.json':timing,'words.proposed.json':observed,'cues.proposed.json':cue_payload,'result.json':record}
    if comparison is not None:payloads['comparison.proposed.json']=comparison
    for name,value in payloads.items():
        p=local(result,name)
        if p.exists() and read_json(p)!=value:raise Blocked('Proposal artifact identity changed')
        if not p.exists():atomic_json(p,value,replace=False)
    atomic_json(local(work,'latest.json'),{'proposal':result.relative_to(work).as_posix(),'result_sha256':file_sha(result/'result.json')})
    return {**record,'proposal':result.relative_to(project['root']).as_posix(),'status':'REVIEW_PROPOSAL_ONLY'}
