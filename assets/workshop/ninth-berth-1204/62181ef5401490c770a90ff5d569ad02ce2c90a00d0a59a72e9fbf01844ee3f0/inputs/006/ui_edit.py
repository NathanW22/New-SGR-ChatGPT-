"""Persistent, scoped UI edits. No campaign writes. Run with gameplay paused."""
import argparse
import copy
from pathlib import Path
from campaign_save import atomic, read, digest, require

BASE = {'header': {'fields':['day','turn','local_time','location','era','countdown']},
        'imagery': {'cinematic':True,'portrait_size':'standard'},
        'status': {'fields':['vitality','force','credits','detection']},
        'menus': {'items':['Character','Inventory','Missions','Contacts','Intel','Galaxy','History','Save'],'collapsible':True},
        'actions': {'numbered':True,'descriptions':True,'emojis':True,'custom_input':True},
        'visuals': {'charts':True,'dossiers':True,'tactical_maps':True},
        'theme': {'style':'cinematic','spacing':'compact'}}

def seal(body):
    return {**body,'sha256':digest(body)}

def load(root):
    obj=read(root/'ui_state.json'); body={k:v for k,v in obj.items() if k!='sha256'}
    require(obj['sha256']==digest(body),'UI integrity failure')
    return body

def init(root):
    root.mkdir(parents=True,exist_ok=True)
    if not (root/'ui_state.json').exists():
        atomic(root/'ui_state.json',seal({'schema':1,'revision':0,'layout':BASE,'history':[],'pending':None}))
    return load(root)

def stage(state, changes):
    require(isinstance(changes,dict) and changes,'Explicit changes required')
    layout=copy.deepcopy(state['layout'])
    for path,value in changes.items():
        parts=path.split('.')
        require(len(parts)==2 and parts[0] in layout and parts[1] in layout[parts[0]],'Unknown UI path: '+path)
        old=layout[parts[0]][parts[1]]
        require(type(old) is type(value),'Invalid value type: '+path)
        if isinstance(old,list): require(all(isinstance(x,str) and x for x in value) and len(set(value))==len(value),'Invalid list')
        if path=='imagery.portrait_size': require(value in ('compact','standard','large'),'Invalid portrait size')
        layout[parts[0]][parts[1]]=value
    state['pending']={'base':state['revision'],'changes':changes,'layout':layout}

def commit(state):
    p=state['pending']; require(p and p['base']==state['revision'],'No current preview')
    state['history'].append({'revision':state['revision'],'layout':state['layout']})
    state['layout']=p['layout']; state['revision']+=1; state['pending']=None

def restore(state,revision):
    require(revision!=state['revision'],'Already active')
    old=next((x for x in state['history'] if x['revision']==revision),None)
    require(old is not None,'Unknown revision')
    state['pending']={'base':state['revision'],'changes':{'restore':revision},'layout':copy.deepcopy(old['layout'])}

def run(root,command,changes=None,revision=None):
    if command in ('status','preview','history') and not (root/'ui_state.json').exists():
        return {'schema':1,'revision':0,'layout':copy.deepcopy(BASE),'history':[],'pending':None}
    state=init(root)
    if command=='stage': stage(state,changes)
    elif command=='apply': commit(state)
    elif command=='cancel': state['pending']=None
    elif command=='restore': restore(state,revision)
    elif command=='undo': restore(state,state['revision']-1)
    elif command not in ('status','preview','history','init'): raise ValueError('Unknown command')
    if command in ('stage','apply','cancel','restore','undo'): atomic(root/'ui_state.json',seal(state))
    return load(root)

if __name__=='__main__':
    import json
    p=argparse.ArgumentParser(); p.add_argument('--save',type=Path,required=True); p.add_argument('command',choices=['init','stage','apply','cancel','restore','undo','status','preview','history']); p.add_argument('--changes',type=json.loads); p.add_argument('--revision',type=int)
    a=p.parse_args(); require((a.save/'campaign_state.json').is_file(),'Folder campaign required'); print(json.dumps(run(a.save/'ui',a.command,a.changes,a.revision),indent=2))
