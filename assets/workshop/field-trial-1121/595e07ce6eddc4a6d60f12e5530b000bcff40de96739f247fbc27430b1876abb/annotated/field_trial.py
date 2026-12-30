"""Compile an isolated three-round training exercise with the actual linked resolver."""
import copy
import json
from pathlib import Path
from progression import seed, run, manage, validate

ROOT=Path(__file__).resolve().parents[1]
MOVES=[
    ('Close and cut','Saber · close distance · aim · parry','saber','close','aim','parry'),
    ('Fire from cover','Blaster · take cover · aim · dodge','blast','cover','aim','dodge'),
    ('Force pulse','Push the sentry back · withdraw · evade · dodge','force','withdraw','evade','dodge'),
    ('Strike the sensor','Unarmed · close distance · evade · parry','strike','close','evade','parry'),
    ('Brace behind the hatch','Guard · take cover · evade · parry','guard','cover','evade','parry'),
    ('Break contact','Escape · withdraw · evade · dodge','escape','withdraw','evade','dodge')]
ALT=('Fire on the move','Blaster · withdraw · evade · dodge','blast','withdraw','evade','dodge')


def initial(armored):
    loc='Dock 12'
    r={'character':dict(id='kestrel',name='Kestrel',character_class='Sentinel pilot',alive=True,
             vitality=27,max_vitality=27,force=20,max_force=20,attributes=dict(agility=68,perception=70,
             force_control=72,force_sensitivity=63,strength=65,combat_aptitude=62,reflexes=69),
             level=4,xp=1380),
       'inventory':dict(owner='kestrel',items=['Personal lightsaber','Concealed blaster','Armored civilian clothing']),
       'gate_run':{'active':False},'history':{'events':[]},'clock_state':{'turn':0},
       'context_pack':{'loc':loc},'npcs':{'records':[dict(id='lock-12',name='Watch spindle',
            public_name='Watch spindle',opposition=dict(location=loc,rating=62,vitality=50,attack=19,range='far'))]}}
    r['progression']=seed(r)
    slots=[('main','Personal lightsaber'),('off','Concealed blaster')]
    if armored:slots.append(('chest','Armored civilian clothing'))
    manage(r,[dict(op='equip',slot=slot,item=name) for slot,name in slots],'dress')
    return r


def branch(r,path='',last=None):
    pc,p=r['character'],r['progression']
    validate(p,pc)
    done=last and last['combat']['status']!='active'
    values=dict(hp=pc['vitality'],fp=pc['force'],level=p['level'],xp=p['xp'],target=p['level_target'],
                ap=p['ap_pool'],round=len(path),distance='far' if not last else last['combat']['range'],
                foe=p['encounters'].get('lock-12',{}).get('hp',50),result=last)
    if done or len(path)>=3:
        if p['ap_pool']:
            stash=copy.deepcopy(r)
            values['crate']=manage(stash,[dict(op='open',level=5)],'crate')
            values['growth']={}
            for k in ['reflexes','engineering','endurance','combat_aptitude']:
                copy_r=copy.deepcopy(stash)
                messages=manage(copy_r,[dict(op='spend',stat=k,amount=1)],'train')
                values['growth'][k]=[copy_r['character']['attributes'][k],messages[0]]
        return values
    values['options']=[]
    for i,m in enumerate(MOVES):
        title,caption,hit,move,bonus,react=ALT if m[2]=='force' and pc['force']<10 else m
        op=dict(op='combat',foe='lock-12',action=hit,move=move,bonus=bonus,reaction=react)
        nxt=copy.deepcopy(r)
        nxt['clock_state']['turn']+=1
        nxt['history']['events'].append({})
        result=run(nxt,r,'play-'+path+str(i),[op])
        values['options'].append([title,caption,branch(nxt,path+str(i),result)])
    return values


def build():
    branches=[branch(initial(armor)) for armor in (True,False)]
    data=json.dumps(branches,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    html=(ROOT/'tools/preview/field-trial.html').read_text()
    (ROOT/'docs/SGR-Field-Trial.html').write_text(html.replace('/*DATA*/',data))


if __name__=='__main__':build()

# SGR ASSET SKILL 1
# field-trial-1121@595e07ce6eddc4a6d60f12e5530b000bcff40de96739f247fbc27430b1876abb
# Output SHA-256 ee1f0c39fa71f235caa092fb75147b42d8453dfb4267676954ede84cabfca522
# Tool Dart 3.14.4 and Python 3
# Source status source
# How Build both equipment branches with python3 tools/field_trial.py using the linked combat resolver.
# Use last-call-160@a95feacc2f6db25e982941652fdaa1f4516de81a5eb2d82986b009ec6de8ccf0 [layout] Retain the local six choices, seventh narrator handoff and mobile presentation.
# Provides [layout] Offline decisions and custom action.
# Provides [mechanics] Resolve rounds, crates and AP with fixed inputs.
# Provides [story] An isolated three-round deadline on a launch dock.
# See stamp.json for settings, input order and exact source hashes.
