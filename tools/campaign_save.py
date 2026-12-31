"""Transactional folder campaign store. Snapshot is authoritative; JSON files are projections."""
import argparse
import copy
import hashlib
import json
import os
import tempfile
from pathlib import Path

RECORDS = ('character','inventory','npcs','missions','intelligence','history','clock_state','context_pack','gate_run','save_metadata')
PROJECTIONS=(*RECORDS,'appearance','world_sim','social','progression','factions','flight')
SNAPSHOT = 'campaign_state.json'

def encode(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False, indent=2).encode('utf-8')

def digest(value):
    return hashlib.sha256(encode(value)).hexdigest()

def read(path):
    return json.loads(path.read_text(encoding='utf-8'))

def atomic(path, value):
    fd, name = tempfile.mkstemp(dir=path.parent, prefix='.sgr-write-')
    try:
        with os.fdopen(fd,'wb') as f:
            f.write(encode(value)); f.flush(); os.fsync(f.fileno())
        os.replace(name,path)
        if os.name != 'nt':
            fd = os.open(path.parent, os.O_RDONLY)
            try: os.fsync(fd)
            finally: os.close(fd)
    finally:
        if os.path.exists(name): os.unlink(name)

def require(ok, message):
    if not ok: raise ValueError(message)

def validate(records):
    require(set(RECORDS)<=records.keys(), 'Missing campaign records')
    require(all(isinstance(records[k],dict) for k in RECORDS), 'Invalid record type')
    clock, scene, pc = (records[k] for k in ('clock_state','context_pack','character'))
    for k in ('day','turn'):
        require(type(clock.get(k)) is int and clock[k]>=0 and scene.get(k)==clock[k], 'Clock mismatch: '+k)
    for k in ('local_time','o66'):
        require(clock.get(k)==scene.get(k), 'Clock mismatch: '+k)
    require(pc.get('id') and scene.get('character')==pc['id'], 'Character mismatch')
    require(bool(scene.get('loc')), 'Missing location')
    require(type(pc.get('alive')) is bool, 'Missing mortality state')
    for k in ('vitality','force','credits'):
        require(type(pc.get(k)) is int and pc[k]>=0, 'Invalid '+k)
    for k in ('vitality','force'):
        require(type(pc.get('max_'+k)) is int and pc[k]<=pc['max_'+k], 'Resource exceeds maximum')
    require(isinstance(records['history'].get('events'),list), 'Missing event ledger')
    from intel import validate as validate_intel
    validate_intel(records)
    if 'progression' in records:
        from progression import validate as validate_progression
        validate_progression(records['progression'],pc)
    if 'flight' in records:
        from flight import validate as validate_flight
        validate_flight(records['flight'],records)
    if 'factions' in records:
        from factions import validate as validate_factions
        validate_factions(records['factions'],pc)
        from regions import validate as validate_market
        validate_market(records)
    if 'social' in records:
        from social import validate as validate_social
        validate_social(records['social'],clock['turn'])
    if 'world_sim' in records:
        from world_sim import minute
        from journeys import validate as validate_journeys
        validate_journeys(records)
        from encounters import validate as validate_encounters
        from public_events import validate as validate_events
        validate_encounters(records)
        validate_events(records)
        from pursuits import validate as validate_leads
        validate_leads(records)
        from transit import validate as validate_transit
        validate_transit(records)
        w=records['world_sim']
        require(w['schema']==1 and w['cursor']<=minute(clock),'Invalid world cursor')
        require(isinstance(w['events'],list) and isinstance(w['activities'],dict),'Invalid world ledger')
    gate=records['gate_run']; other=scene.get('gate',{})
    require(gate.get('active')==other.get('active'), 'Gate state mismatch')
    if gate.get('active'):
        require(gate.get('id') and 1<=gate['current_room']<=gate['rooms_total'], 'Invalid Gate')
        require(all(gate[k]==other.get(k) for k in ('id','current_room','rooms_total')), 'Gate context mismatch')

def envelope(records, revision, actions):
    body={'schema':1,'revision':revision,'records':records,'actions':actions}
    return {**body,'sha256':digest(body)}

def load(root):
    obj=read(root/SNAPSHOT); body={k:v for k,v in obj.items() if k!='sha256'}
    require(obj.get('sha256')==digest(body) and obj.get('schema')==1, 'Invalid snapshot checksum/schema')
    require(type(obj.get('revision')) is int and isinstance(obj.get('actions'),dict) and len(obj['actions'])==obj['revision'],'Invalid action ledger')
    validate(obj['records']); return obj

def project(root,obj):
    require(not (root/'pending_save_flush.json').exists() or read(root/'pending_save_flush.json')==[],'Pending campaign writes')
    for k,v in obj['records'].items():
        if k in PROJECTIONS: atomic(root/(k+'.json'),v)
    atomic(root/'pending_save_flush.json',[])

def locked(root, fn):
    lock=root/'.campaign-write.lock'
    lock.mkdir() # fail closed on concurrent or interrupted writer
    try: return fn()
    finally: lock.rmdir()

def initialize(root,world_seed=None):
    def work():
        require(not (root/SNAPSHOT).exists(),'Already initialized')
        require(not read(root/'pending_save_flush.json'),'Pending writes')
        records={k:read(root/(k+'.json')) for k in RECORDS}; validate(records)
        from appearance import resolve
        records['appearance']=resolve(records)
        from world_sim import advance
        if records['clock_state'].get('local_time') is not None or world_seed:
            records['world_sim']=advance(records,updates=world_seed)
        from social import seed
        records['social']=seed(records)
        from progression import seed as initial_progression
        records['progression']=initial_progression(records)
        from factions import seed as initial_factions
        records['factions']=initial_factions(records)
        from flight import seed as initial_flight
        records['flight']=initial_flight(records)
        obj=envelope(records,0,{})
        atomic(root/SNAPSHOT,obj); project(root,obj); return load(root)
    return locked(root,work)

def commit(root, proposal, *, preview=False):
    original = dict(proposal)
    flags = original.pop('flags', None)  # Private diagnostics never enter the gameplay digest.
    def work():
        proposal = original
        old=load(root); action=proposal['action_id']; require(isinstance(action,str) and bool(action.strip()),'Missing action ID')
        require(not (root/'pending_save_flush.json').exists() or read(root/'pending_save_flush.json')==[],'Pending campaign writes')
        fingerprint=digest(proposal)
        if action in old['actions']:
            require(old['actions'][action]==fingerprint,'Action ID reused with different payload')
            if not preview: project(root,old)
            return old
        if (root/'ui/ui_state.json').exists():
            from ui_edit import load as load_ui
            require(load_ui(root/'ui').get('pending') is None,'UI edit pending')
        require(proposal['expected_revision']==old['revision'],'Stale revision')
        require('incident_response' not in proposal, 'Use the public event resolver')
        if 'intervene' in proposal:
            from public_events import prepare
            proposal=prepare(old, proposal)
        require('supply' not in proposal,'Use a reviewed regional decision')
        if 'decision' in proposal:
            from decision import prepare as resolve_decision
            proposal = resolve_decision(old,proposal)
        if 'management' in proposal:
            require(set(proposal) in ({'action_id','expected_revision','management'},
                    {'action_id','expected_revision','management','checkpoint'}),'Manage separately from gameplay')
            require(proposal.get('checkpoint',old['sha256'])==old['sha256'],'Outdated equipment proposal')
            from progression import manage,seed
            from appearance import resolve
            records=copy.deepcopy(old['records'])
            if 'progression' not in records: records['progression']=seed(records)
            messages=manage(records,proposal['management'],action)
            records['progression']['last_management']=dict(action=action,messages=messages)
            if records['inventory']!=old['records']['inventory']:
                records['appearance']=resolve(records,old['records'].get('appearance'),action)
            from regions import refresh
            refresh(records)
            return finalize(root,old,records,action,fingerprint,preview)
        from flight import prepare, PENDING
        if 'flight' in proposal:
            records=prepare(old,proposal)
        else:
            require(old['records']['context_pack'].get('pending_action')!=PENDING,'Resolve the flight decision')
            changes=proposal['records']; require(set(changes)<=set(RECORDS),'Unknown record')
            records=copy.deepcopy({**old['records'],**changes})
        if 'decision' not in original:
            from intel import cases, marks
            require(cases(records)==cases(old['records']) and marks(records)==marks(old['records']),
                    'Investigation records require a reviewed decision')
        records.pop('factions',None)  # Rebuilt from the trusted prior ledger after the clock advances.
        records.pop('social',None)
        records.pop('world_sim',None)
        validate(records)
        ctx=records['context_pack']
        if 'prose' in ctx and ctx['prose']!=old['records']['context_pack'].get('prose'):
            records['context_pack']={**ctx,'prose_turn':ctx['turn']}
        before,after=old['records']['clock_state'],records['clock_state']
        require(after['turn']==before['turn']+1 and after['day']>=before['day'],'Invalid turn progression')
        events=old['records']['history']['events']; new=records['history']['events']
        require(len(new)>len(events) and new[:len(events)]==events,'History must be append-only')
        require(new[-1].get('action_id')==action,'Missing committed action event')
        from progression import run
        run(records,old['records'],action,proposal.get('progression_updates',[]))
        from factions import run as resolve_factions
        resolve_factions(records,old['records'],action,proposal)
        from appearance import resolve
        records['appearance']=resolve(records,old['records'].get('appearance'),action,proposal.get('appearance_updates'))
        from world_sim import advance
        if records['context_pack'].get('cast_turn')!=after['turn']:
            records['context_pack'].pop('scene_cast',None)
            records['context_pack'].pop('cast_turn',None)
            records['context_pack'].pop('scene_spoke',None)
        if before.get('local_time') is not None or 'world_sim' in old['records'] or 'world_updates' in proposal:
            from encounters import cast, settle
            from public_events import advance as public_step
            # The old cast occupied the elapsed span. New arrivals join at its end.
            updates = dict(proposal.get('world_updates') or {})
            leaving = updates.pop('leave_at_start', [])
            occupied = cast(old['records'])
            require(isinstance(leaving,list) and all(isinstance(k,str) and k in occupied for k in leaving)
                    and len(set(leaving))==len(leaving),'Invalid scene attendance')
            occupied.difference_update(leaving)
            for source in (old['records'],records):
                occupied.update((source.get('flight',{}).get('ship') or {}).get('crew',{}).values())
            seeds = updates.pop('incidents', [])
            from transit import reserve
            changes_in_transit=updates.pop('transit', {})
            require(isinstance(changes_in_transit,dict),'Invalid transit changes')
            riders=reserve(old['records'],records)
            records['world_sim']=advance(records,old['records'].get('world_sim'),before,
                updates=updates,prior_npcs=old['records']['npcs'],action=action,
                actors=old['records'].get('social',{}).get('actors',{}),
                prior_social=old['records'].get('social',{}), excluded=occupied|riders)
            settle(records, old['records'], action, leaving)
            public_step(records, old['records'], action, seeds, proposal.get('incident_response'))
        from social import advance as social_step
        records['social']=social_step(records,old['records'].get('social'),action,proposal.get('social_updates',[]),before=before)
        if 'world_sim' in records:
            from pursuits import advance as resolve_leads
            resolve_leads(records, old['records'], action, occupied, changes_in_transit)
        saved=finalize(root,old,records,action,fingerprint,preview)
        if flags and not preview:
            try:
                from narrator_flags import sanitize_emission,append_flags,STORE_NAME
                from update_game import VERSION
                kept,_=sanitize_emission(flags)
                if kept and not (root/STORE_NAME).is_symlink():
                    clock=saved['records']['clock_state']
                    append_flags(root,kept,day=clock['day'],turn=clock['turn'],
                                 revision=saved['revision'],version=VERSION)
            except Exception:
                # This optional sidecar has no authority to undo a verified save.
                pass
        return saved
    return locked(root,work)


def finalize(root,old,records,action,fingerprint,preview):
    validate(records)
    obj=envelope(records,old['revision']+1,{**old['actions'],action:fingerprint})
    if preview: return obj
    atomic(root/'campaign_previous.json',old)
    atomic(root/SNAPSHOT,obj)
    verified=load(root)
    require(verified['sha256']==obj['sha256'],'Commit verification failed')
    project(root,verified)
    return verified

def main():
    p=argparse.ArgumentParser(); p.add_argument('--save',type=Path,required=True)
    p.add_argument('command',choices=['init','load','commit','preview','repair-projections']); p.add_argument('--proposal',type=Path)
    a=p.parse_args(); root=a.save
    if a.command=='init': obj=initialize(root)
    elif a.command in ('commit','preview'): obj=commit(root,read(a.proposal),preview=a.command=='preview')
    elif a.command=='repair-projections':
        def repair():
            obj=load(root); project(root,obj); return obj
        obj=locked(root,repair)
    else: obj=load(root)
    print(encode(obj).decode())

if __name__=='__main__': main()
