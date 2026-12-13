# Copyright (C) 2026 LotteWS. GNU GPL v3; see LICENSE.
"""Game-independent, version-checked replacement of existing Connected Storage files."""
import copy
import math
import time
import uuid
from pathlib import Path
from . import errors, workspaces
from .backup import backup,verify,select_container
from .common import ToolError,read_json,require_gta6,write_json,safe_file,sha,canonical,now
from .storage import atoms_of,rebuild_manifest,reference_fingerprint


def prepare(workspace,selected,mode,directory,*,put_back=None):
    if mode not in ('edited','restore'):raise ToolError('Unknown upload mode')
    workspace=Path(workspace).resolve();w,b=workspaces.load(workspace)
    names=list(dict.fromkeys(selected))
    if not names:raise ToolError('Select at least one save container')
    if any(n not in {c['name'] for c in w['containers']} for n in names):raise ToolError('Unknown selected container')
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=False)
    plan={'schema':1,'id':uuid.uuid4().hex,'mode':mode,'workspace':str(workspace),
          'backup_sha256':sha((workspace/'backup.json').read_bytes()),'target':b['target'],'containers':[],'createdAt':now()}
    if put_back is not None:
        plan['putBack'] = put_back
    for name in names:
        original=select_container(b,name,'download')
        files=next(c['files'] for c in w['containers'] if c['name']==name);changes=[]
        for f in files:
            a=next(a for a in original['atoms'] if a['name']==f['name'])
            source=a['path'] if mode=='restore' else f['path']
            raw=safe_file(workspace,source).read_bytes()
            if mode=='edited' and sha(raw)==a['sha256']:continue
            relative=f"payload/{len(plan['containers']):04d}/{len(changes):04d}.bin"
            p=safe_file(directory,relative);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
            changes.append({'name':f['name'],'source':source,'path':relative,'size':len(raw),'sha256':sha(raw),'atom':str(uuid.uuid4()).upper()+',binary'})
        if changes:
            if not name.lower().endswith(',savedgame'):raise ToolError('This container does not use the supported savedGame update protocol')
            plan['containers'].append({'name':name,'displayName':original['container'].get('displayName',name),'changes':changes})
    if not plan['containers']:raise ToolError('No local changes to upload')
    write_json(directory/'plan.json',plan,exclusive=True)
    return plan


def validate_plan(directory):
    directory=Path(directory);p=read_json(directory/'plan.json');root=Path(p['workspace'])
    if p.get('schema')!=1 or p.get('mode') not in ('edited','restore'):raise ToolError('Unsupported upload plan')
    w,b=workspaces.load(root)
    if b['target']!=p['target'] or sha((root/'backup.json').read_bytes())!=p['backup_sha256']:raise ToolError('Original backup changed after upload preview')
    seen=set();new_ids=set()
    for container in p['containers']:
        if container['name'] in seen:raise ToolError('Duplicate planned container')
        seen.add(container['name']);c=select_container(b,container['name'],'download');old={a['name']:a for a in c['atoms']}
        changes=container['changes']
        if not changes or len({a['name'] for a in changes})!=len(changes):raise ToolError('Empty or duplicate planned changes')
        files={f['name']:f['path'] for x in w['containers'] if x['name']==container['name'] for f in x['files']}
        for a in changes:
            if a['name'] not in old:raise ToolError('Upload would add an unbacked file')
            expected_source=old[a['name']]['path'] if p['mode']=='restore' else files[a['name']]
            if a['source']!=expected_source:raise ToolError('Unexpected planned source file')
            atoms_of({'atoms':[{'name':a['name'],'atom':a['atom'],'size':a['size']}]})
            ident=a['atom'].split(',')[0].lower()
            if ident in new_ids:raise ToolError('Duplicate new object identifier')
            new_ids.add(ident)
            raw=safe_file(directory,a['path']).read_bytes()
            if len(raw)!=a['size'] or sha(raw)!=a['sha256'] or raw!=safe_file(root,expected_source).read_bytes():
                raise ToolError('Local files changed after preview; prepare the upload again')
    if not seen:raise ToolError('Empty upload plan')
    return p,b


def same_target(a,b):
    return all(str(a.get(k,''))==str(b.get(k,'')) for k in ('xuid','title_id','scid','pfn'))


# 1.57.0 (roxxiee.5oh, Discord, 10 Dec 2026): when another device holds the cloud's lock (AcquireLock: HTTP 409, service
# code 2019, "locked by another client"), a send waits and asks again with the same lock id: these seconds between tries,
# 3 minutes in all, or what the answer's Retry-After asks for (5 s to 2 minutes). How long the cloud keeps a lock nobody
# gives back is not known; this only covers a game that closes, or a lock that ends, while Save Garage waits.
LOCK_WAITS=(30,30,60,60)


def take_lock(storage,record,wait=None):
    """storage.acquire_lock(), waiting between tries while another device holds the lock (wait(seconds, try, tries) is
    True when Cancel stopped it). The lock error it ends with carries lock_waited: the seconds waited for it."""
    start=time.monotonic()
    for attempt in range(len(LOCK_WAITS)+1):
        try:
            return storage.acquire_lock()
        except Exception as exc:
            if wait is None or not errors.lock_refusal(exc):raise
            if attempt<len(LOCK_WAITS):
                seconds=LOCK_WAITS[attempt];asked=getattr(exc,'retry_after',None)
                if asked:seconds=min(max(int(math.ceil(asked)),5),120)
                record('LockWait',seconds=seconds,attempt=attempt+1)
                if not wait(seconds,attempt+1,len(LOCK_WAITS)):continue
            exc.lock_waited=int(time.monotonic()-start)
            raise


def execute(storage,directory,after_path,progress=lambda *args,**kwargs:None,wait=None):
    directory=Path(directory);plan,source=validate_plan(directory);require_gta6(plan['target']);require_gta6(storage.target)
    if not same_target(plan['target'],storage.target) or storage.identity.xuid!=plan['target']['xuid']:raise ToolError('The connected account or game differs from the upload preview')
    if storage.http.audit.environment!='microsoft-live' and not storage.http.mock:raise ToolError('Unsupported transport environment')
    if source['environment']!=storage.http.audit.environment:raise ToolError('Backup and connection environments differ')
    journal={'schema':1,'target':plan['target'],'plan':str(directory/'plan.json'),'startedAt':now(),'outcome':'in-progress',
             'before':str(directory/'before-upload'),'containers':[],'events':[],'cloud_verified':False}
    locked=False;updated=False;update_attempted=False
    def record(stage,atom=None,**fields):
        journal['events'].append({'time':now(),'stage':stage,**({'atom':atom} if atom else {}),**fields})
        journal['stage']=stage;write_json(directory/'journal.json',journal);progress(stage)
    record('Preflight')
    try:
        # a lock an earlier send may still hold (its answer never came, or its release failed): given back first
        leftover=storage.release_leftover() if hasattr(storage,'release_leftover') else None
        if leftover:record('ReleaseLeftoverLock',result=leftover)
        take_lock(storage,record,wait);locked=True;record('AcquireLock')
        fresh=backup(storage,directory/'before-upload');record('IndependentBackupVerified')
        preflight={}
        ids={a['atom'].split(',')[0].lower() for c in fresh['containers'] for a in c['atoms']}
        for entry in plan['containers']:
            # the save's container in the list just read from the cloud (backup.select_container, 1.58.0): one that
            # differs from the download's name in upper/lower case only is taken for a send of edits alone, where the
            # checks below then require its version and manifest to be exactly the download's
            before=select_container(fresh,entry['name'],'cloud',fold_case=plan['mode']=='edited')
            old=select_container(source,entry['name'],'download')
            if before['container']['fileName']!=entry['name']:record('CloudNameCase',name=entry['name'],cloud=before['container']['fileName'])
            if not before.get('etag'):raise ToolError('The server returned no version; upload refused')
            if {a['name'] for a in before['atoms']}!={a['name'] for a in old['atoms']}:raise ToolError('The cloud file set differs from this backup')
            if plan['mode']=='edited':
                original_manifest=read_json(safe_file(Path(plan['workspace']),old['manifest_path']))
                latest_manifest=read_json(safe_file(directory/'before-upload',before['manifest_path']))
                if not old.get('etag') or before['etag']!=old['etag'] or canonical(original_manifest)!=canonical(latest_manifest):
                    raise ToolError('Cloud save changed since download; download a fresh copy before editing')
            if any(a['atom'].split(',')[0].lower() in ids for a in entry['changes']):raise ToolError('New object identifier conflicts with an existing cloud object')
            preflight[entry['name']]=before
        for entry in plan['containers']:
            before=preflight[entry['name']];name=before['container']['fileName']    # the cloud's own name for it
            current,response=storage.manifest(name);old=read_json(safe_file(directory/'before-upload',before['manifest_path']))
            etag=response.headers.get('etag') or before['etag']
            if canonical(current)!=canonical(old) or etag!=before['etag']:raise ToolError('Concurrent cloud modification; no further save will be written')
            replacements={}
            for a in entry['changes']:
                storage.upload_atom(a['atom'].split(',')[0],safe_file(directory,a['path']).read_bytes(),record)
                replacements[a['name']]={'atom':a['atom'],'size':a['size']}
            intended=rebuild_manifest(current,replacements)
            again,rr=storage.manifest(name)
            if canonical(again)!=canonical(current) or (rr.headers.get('etag') and rr.headers['etag']!=etag):raise ToolError('Cloud changed while preparing files; no index update performed')
            expected={a['name']:{'size':a['size'],'sha256':a['sha256']} for a in before['atoms']}
            expected.update({a['name']:{'size':a['size'],'sha256':a['sha256']} for a in entry['changes']})
            status={'name':name,'state':'index-update-started','intended':intended,'expected':expected}
            journal['containers'].append(status);record('BeforeUpdateSavedGame')
            update_attempted=True
            storage.update(before['container'],intended,etag);updated=True;record('UpdateSavedGame')
            returned,_=storage.manifest(name)
            if reference_fingerprint(returned)!=reference_fingerprint(intended):raise ToolError('Cloud reference verification failed')
            for atom in atoms_of(returned):
                raw=storage.download(atom['atom']);want=expected[atom['name']]
                if len(raw)!=want['size'] or sha(raw)!=want['sha256']:raise ToolError('Cloud readback differs from the local files')
            status['state']='verified';record('CloudReadbackVerified')
        journal['content_verified']=True
    except Exception as exc:
        journal['outcome']='partial-or-uncertain' if journal['containers'] else 'not-written'
        record('Failed',error_type=type(exc).__name__,index_update_confirmed=updated)
        raise
    finally:
        # also after an AcquireLock that got no answer (lock_ext still set): the cloud may have given the lock
        if locked or getattr(storage,'lock_ext',None):
            try:
                storage.release_lock(uploaded=updated or update_attempted)
                journal['release_confirmed']=True;record('ReleaseLock')
            except Exception as exc:
                journal['lock_release_failed']=True;record('ReleaseLockFailed',error_type=type(exc).__name__)
    # A successful read while our lock is held is not a completed handoff. In 1.57.0 a
    # failed DELETE /lock?newSavesUploaded=true still returned "verified" to the UI.
    if not journal.get('release_confirmed'):
        journal['outcome']='finalize-pending';record('FinalizePending')
        raise errors.CodedError('xbox_finalize_pending', 'The edited cloud files were read back, but releasing the upload lock was not acknowledged.')
    return _complete(storage,directory,journal,after_path,record)


def _complete(storage,directory,journal,after_path,record):
    """Certify a stable, fresh cloud snapshot AFTER the upload lock was released."""
    journal['cloud_verified']=False
    try:
        fresh=backup(storage,after_path)
        for entry in journal['containers']:
            try:
                actual=select_container(fresh,entry['name'],'cloud')
            except errors.CodedError as exc:
                # The write already happened. A missing or ambiguous slot now is
                # a failed verification, not a preflight refusal to write.
                raise errors.CodedError('xbox_cloud_copy_changed', 'The uploaded slot is no longer unique in the cloud.') from exc
            manifest=read_json(safe_file(after_path,actual['manifest_path']))
            actual_files={a['name']:{'size':a['size'],'sha256':a['sha256']} for a in actual['atoms']}
            if reference_fingerprint(manifest)!=reference_fingerprint(entry['intended']) or actual_files!=entry['expected']:
                raise errors.CodedError('xbox_cloud_copy_changed', 'The cloud copy changed after the upload lock was released.')
        journal.update(after=str(after_path),cloud_verified=True,outcome='verified',verifiedAt=now())
        journal.pop('lock_release_failed',None)
        journal.pop('warning',None)
        record('PostReleaseReadbackVerified');record('Complete')
        return journal
    except Exception as exc:
        journal['outcome']='cloud-changed' if getattr(exc,'code',None)=='xbox_cloud_copy_changed' else 'verification-pending'
        record('PostReleaseVerificationFailed',error_type=type(exc).__name__)
        if journal['outcome']=='cloud-changed':raise
        raise errors.CodedError('xbox_verify_pending', 'The upload lock was released, but the final cloud read-back did not finish.') from exc


def resume(storage,directory,after_path,progress=lambda stage:None,wait=None):
    """Finish an existing send only; never upload atoms or overwrite a cloud save."""
    directory=Path(directory);journal=read_json(directory/'journal.json')
    result=reconcile(storage,directory)  # validates account/game before any lock operation
    if not result['cloud_verified']:
        raise errors.CodedError('xbox_cloud_copy_changed', 'The cloud no longer matches this send. Nothing was overwritten.')
    journal['cloud_verified']=False
    def record(stage,**fields):
        journal['events'].append({'time':now(),'stage':stage,**fields})
        journal['stage']=stage;write_json(directory/'journal.json',journal);progress(stage)
    if not journal.get('release_confirmed') or journal.get('lock_release_failed'):
        try:
            left=storage.release_leftover(uploaded=True) if hasattr(storage,'release_leftover') else None
            if left=='failed':raise ToolError('The previous upload lock is still unconfirmed')
            if left is None:
                # Old releases may have lost the lock receipt. Obtain our own lock,
                # then notify the service of the already-verified save, without rewriting it.
                take_lock(storage,record,wait)
                storage.release_lock(uploaded=True)
            journal['release_confirmed']=True
            journal.pop('lock_release_failed',None)
            record('ReleaseLock')
        except Exception as exc:
            journal.update(lock_release_failed=True,outcome='finalize-pending')
            record('ReleaseLockFailed',error_type=type(exc).__name__)
            raise errors.CodedError('xbox_finalize_pending', 'The previous upload handoff is still unconfirmed.') from exc
    return _complete(storage,directory,journal,after_path,record)


def reconcile(storage,directory):
    directory=Path(directory);journal=read_json(directory/'journal.json');plan=read_json(directory/'plan.json')
    require_gta6(journal['target']);require_gta6(storage.target)
    if not same_target(journal['target'],storage.target) or storage.identity.xuid!=journal['target']['xuid']:
        raise ToolError('Journal belongs to another game or account')
    result=[]
    for entry in journal['containers']:
        actual,_=storage.manifest(entry['name']);matches=reference_fingerprint(actual)==reference_fingerprint(entry['intended'])
        if matches:
            for a in atoms_of(actual):
                raw=storage.download(a['atom']);want=entry['expected'][a['name']]
                if len(raw)!=want['size'] or sha(raw)!=want['sha256']:matches=False;break
            # The console can sync while this read is in progress. Certify neither
            # a mixture of revisions nor data whose references changed mid-check.
            again,_=storage.manifest(entry['name'])
            if canonical(again)!=canonical(actual):matches=False
        result.append({'name':entry['name'],'verified':matches})
    verified=len(result)==len(plan['containers']) and all(r['verified'] for r in result)
    return {'cloud_verified':verified,'containers':result,'before':journal['before'],'read_only':True,'checkedAt':now()}
