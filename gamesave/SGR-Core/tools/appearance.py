"""Deterministic appearance ledger embedded in the campaign transaction.
Artwork is a derived cache, never a source of gameplay facts.
"""
import copy
import hashlib
from pathlib import Path
from portrait_brief import profile, recipe
from portrait_view import stock, visible
from asset_bridge import archive_portrait, plan_source
from campaign_save import digest, require, atomic, read

FIELDS = {'equipment','injuries','cybernetics','corruption','disguise','physical_traits','age','condition'}
CANON = {'mace_windu':'live-action: Mace Windu', 'san_hill':'live-action: San Hill'}

def resolve(records, previous=None, action=None, updates=None):
    state=copy.deepcopy(previous or {'schema':1,'characters':{}})
    require(state['schema']==1,'Unknown appearance schema')
    pc=records['character']; profiles=[pc]+records['npcs'].get('records',[])
    updates=updates or {}; ids={p['id'] for p in profiles}
    require(len(ids)==len(profiles) and all(isinstance(i,str) and i.strip() for i in ids),'Duplicate or missing character ID')
    require(set(updates)<=ids,'Unknown appearance subject')
    for p in profiles:
        cid=p['id']; entry=state['characters'].get(cid)
        age,species,traits=profile(p)
        if entry is None:
            identity={'id':cid,'name':p.get('name'),'species':species, 'reference':CANON.get(cid,'original profile'), 'traits':traits}
            entry={'identity':identity,'history':[],'current':None,'known':None}
            state['characters'][cid]=entry
        old=entry['current']; visual=copy.deepcopy(old['visual'] if old else {'age':age,'physical_traits':entry['identity']['traits']})
        if age is not None: visual['age']=age
        # Explicit equipped slots only; possession is not equipment.
        if cid==pc['id'] and 'equipped' in records['inventory']:
            visual['equipment']=records['inventory']['equipped']
        change=updates.get(cid,{})
        require(set(change)<= {'visual','observed'},'Unknown appearance operation')
        if action and old and change.get('observed') is True and traits:
            prior=visual.get('physical_traits')
            if isinstance(prior,dict):
                visual['physical_traits']={**traits,**prior}
        if cid!=pc['id'] and (not old or change.get('observed') is True):
            items=(p.get('dossier') or {}).get('Inventory')
            if 'equipped' in p:
                visual['equipment']=p['equipped']
            elif isinstance(items,list) and (not old or any(isinstance(i,dict) and 'storage' in i for i in items)):
                worn=[i['name'] for i in items if isinstance(i,dict) and visible(i)
                      and i.get('storage')=='Equipped' and i.get('confirmed',True) and i.get('name')]
                if worn or 'equipment' in visual:
                    visual['equipment']=worn
        patch=change.get('visual',{})
        require(set(patch)<=FIELDS,'Unknown appearance field')
        require(not patch or action,'Appearance changes require committed event')
        for key in ('injuries','cybernetics'):
            if key in patch:
                require(isinstance(patch[key],list),'Expected body modification list')
                prior={x['id']:x for x in visual.get(key,[])}
                seen=set()
                for item in patch[key]:
                    require(isinstance(item,dict) and item.get('id') and item.get('location') and item.get('origin_action'),'Missing body modification provenance')
                    require(item['id'] not in seen,'Duplicate modification'); seen.add(item['id'])
                    if item['id'] in prior: require(item['origin_action']==prior[item['id']]['origin_action'],'Cannot rewrite origin')
                    else: require(item['origin_action']==action,'New modification must link to current action')
                require(set(prior)<=seen,'Retain historical modifications; mark healed or removed instead')
        if 'equipment' in patch:
            require(isinstance(patch['equipment'],(dict,list)),'Use observed equipment slots or items')
            if cid==pc['id'] and 'equipped' in records['inventory']:
                require(patch['equipment']==records['inventory']['equipped'],'Equipment disagrees with inventory')
        if 'disguise' in patch:
            mask=patch['disguise']
            require(mask is None or type(mask) is bool or isinstance(mask,dict) or
                    (isinstance(mask,str) and mask.strip()),'Use a visible disguise or clear it')
        visual.update(copy.deepcopy(patch))
        if 'corruption' in visual: require(type(visual['corruption']) is int and 0<=visual['corruption']<=5,'Invalid manifestation stage')
        fingerprint=digest({'identity':entry['identity'],'visual':visual})
        if old is None or old['fingerprint']!=fingerprint:
            rev={'fingerprint':fingerprint,'visual':visual,'turn':records['clock_state']['turn'],'action':action}
            entry['history'].append(rev); entry['current']=rev
        if cid==pc['id'] or change.get('observed') is True or (old is None and change.get('observed',True) and p.get('known',True) and not p.get('hidden') and not p.get('private')):
            previous_fp=entry.get('known')
            if previous_fp and previous_fp!=fingerprint and cid!=pc['id']:
                # Do not retire known artwork for changes concealed from the observer.
                from portrait_view import details
                def observed(v):
                    extra={} if v.get('disguise') else {k:x for k,x in v.items()
                           if k not in ('equipment','injuries','cybernetics','disguise','condition')}
                    return list(details(v)),extra
                last=public(state,cid)['appearance']
                if last and observed(last['visual'])==observed(visual):
                    entry['observed_turn']=records['clock_state']['turn']
                    continue
            if previous_fp!=fingerprint:
                entry['observed_count']=entry.get('observed_count',int(bool(previous_fp)))+1
                entry['observed_turn']=records['clock_state']['turn']
                if previous_fp:
                    seen=entry.setdefault('observed_references',[])
                    if previous_fp not in seen:
                        seen.append(previous_fp)
            elif change.get('observed') is True:
                entry['observed_turn']=records['clock_state']['turn']
            entry['known']=entry['current']['fingerprint']
            entry['known_turn']=entry['current']['turn']
    return state

def public(state,cid):
    e=state['characters'][cid]; rev=next((r for r in reversed(e['history']) if r['fingerprint']==e['known'] and r['turn']==e.get('known_turn',r['turn'])),None)
    return {'id':cid,'appearance':rev} # identity metadata can reveal secret names

def prior_art(entry,folder,known):
    # Restrict references to archived, verified artwork for this character.
    if known['visual'].get('disguise'):
        return None
    observed=set(entry.get('observed_references',[]))
    for old in reversed(entry['history']):
        fp=old['fingerprint']
        if fp not in observed or fp==known['fingerprint'] or old['visual'].get('disguise'):
            continue
        image=folder/(fp+'.png')
        meta=folder/(fp+'.json')
        if image.is_file() and meta.is_file():
            info=read(meta)
            require(info.get('fingerprint')==fp and info.get('sha256')==hashlib.sha256(image.read_bytes()).hexdigest(),
                    'Historical artwork checksum mismatch')
            return image.resolve()
        bundled=stock(entry['identity']['id'],fp)
        if bundled:
            return bundled[0]
    return None


def request(root,cid,palette='auto'):
    from campaign_save import load
    obj=load(root); state=obj['records']['appearance']; result=public(state,cid)
    require(result['appearance'] is not None,'No observed appearance')
    fp=result['appearance']['fingerprint']; folder=root/'appearance'/'assets'
    prior=prior_art(state['characters'][cid],folder,result['appearance'])
    result['generation']=recipe(result['appearance']['visual'],prior,palette)
    result['brief']=result['generation']['args']['prompt']
    path=folder/(fp+'.png'); meta=folder/(fp+'.json')
    if path.exists() and meta.exists():
        require(read(meta).get('fingerprint')==fp and read(meta)['sha256']==hashlib.sha256(path.read_bytes()).hexdigest(),'Artwork checksum mismatch')
        return {**result,'status':'cached','asset':str(path),'asset_skill':read(meta).get('asset_skill')}
    bundled=stock(cid,fp)
    if bundled:
        return {**result,'status':'cached','asset':str(bundled[0]),'asset_skill':bundled[1]}
    return {**result,'status':'pending','asset':None}

def attach(root,cid,source,expected,palette='auto',*,code=None,composition=None):
    from campaign_save import locked
    return locked(root,lambda:_attach(root,cid,source,expected,palette,code,composition))

def _attach(root,cid,source,expected,palette,code,composition):
    import os,tempfile
    result=request(root,cid,palette); fp=result['appearance']['fingerprint']
    require(fp==expected,'Appearance changed while artwork was pending. Request the current portrait.')
    require(not source.is_symlink(),'Linked portrait')
    data=source.read_bytes()
    require(data.startswith(b'\x89PNG\r\n\x1a\n'),'PNG required')
    require(not (root/'appearance').is_symlink() and not (root/'appearance/assets').is_symlink(),'Linked portrait directory')
    folder=root/'appearance'/'assets'; folder.mkdir(parents=True,exist_ok=True); target=folder/(fp+'.png')
    require(not target.exists(),'Existing artwork must be retained')
    skill=archive_portrait(root,result,data,code,composition)
    fd,name=tempfile.mkstemp(dir=folder)
    try:
        with os.fdopen(fd,'wb') as f: f.write(data); f.flush(); os.fsync(f.fileno())
        os.replace(name,target)
    finally:
        if os.path.exists(name): os.unlink(name)
    gen=result['generation']
    atomic(folder/(fp+'.json'),{'asset_skill':skill,'sha256':hashlib.sha256(data).hexdigest(),'fingerprint':fp,
           'requested_style':gen['style'],'requested_palette':gen['palette'],
           'requested_prompt':result['brief'],'reference_hashes':[
               hashlib.sha256(Path(path).read_bytes()).hexdigest() for path in gen['args']['referenced_image_paths']]})
    return request(root,cid,palette)

if __name__=='__main__':
    import argparse,json
    p=argparse.ArgumentParser()
    p.add_argument('--save',type=Path,required=True)
    p.add_argument('command',choices=['request','attach','render-plan'])
    p.add_argument('id')
    p.add_argument('--png',type=Path)
    p.add_argument('--source',type=Path,help='Actual generating script or exact request')
    p.add_argument('--composition',type=Path,help='Saved output of asset_skills.py compose')
    p.add_argument('--plan-only',action='store_true',help='Historical art with an unconfirmed request')
    p.add_argument('--write-call',type=Path,help='Write the proposed image tool call outside the campaign')
    p.add_argument('--fingerprint')
    p.add_argument('--palette',default='auto',choices=['auto','ritual','hunt','city','neutral'])
    a=p.parse_args()
    if a.command=='attach':
        if not (a.png and a.fingerprint): p.error('Attach requires --png and --fingerprint')
        if bool(a.source)==a.plan_only: p.error('Provide --source for new art or --plan-only for an unconfirmed request')
        response=attach(a.save,a.id,a.png,a.fingerprint,a.palette,code=a.source,composition=a.composition)
    else:
        response=request(a.save,a.id,a.palette)
        if a.write_call:
            require(a.save.resolve() not in a.write_call.resolve().parents,'Keep pending calls outside the save')
            with a.write_call.open('x',encoding='utf-8') as out: out.write(plan_source(response['generation']))
        if a.command=='render-plan':
            response={'fingerprint':response['appearance']['fingerprint'],
                      'status':response['status'],'asset':response['asset'],**response['generation']}
    print(json.dumps(response,indent=2,ensure_ascii=False))
