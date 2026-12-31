"""Export only the current player's advancement options and compatible possessions."""
import argparse
import json
from pathlib import Path
from campaign_save import load, require
from progression import summary, stat, STATS, SLOTS, equipment, compatible, owned, SKILLS, two_handed
from ui_edit import run

ROOT=Path(__file__).resolve().parents[1]


def model(save):
    s=load(save)
    r=s['records']
    pc,inv=r['character'],r['inventory']
    require('progression' in r,'Install the matching campaign update first')
    p=r['progression']
    view=summary(r)
    items=list(dict.fromkeys(x for x in owned(inv) if isinstance(x,str) and x))
    slots=view.pop('equipped')
    require(isinstance(slots,dict) and not ('body' in slots and 'chest' in slots),'Review legacy equipment')
    current={('chest' if k=='body' else k):v for k,v in slots.items() if isinstance(v,str)}
    choices={}
    for name in items:
        rule=equipment(p,name)
        if rule:
            group,effect,value=rule
            choices[name]=dict(slots=[k for k in SLOTS if compatible(k,group)],effect=effect,value=value,two_handed=two_handed(name))
    enabled=pc['alive'] and not p['combat'] and not r['gate_run'].get('active') and (
        r['context_pack'].get('pending_action') is None and not run(save/'ui','status').get('pending'))
    return dict(name=pc['name'],role=pc.get('character_class'),clock=r['clock_state']['turn'],
                checkpoint=s['sha256'],revision=s['revision'],items=items,current=current,
                stats={k:stat(pc,k) for k in STATS},allowed=choices,available=enabled,
                slots=SLOTS,skills=SKILLS,**view)


def export(save,out):
    require(not out.resolve().is_relative_to(save.resolve()),'Export outside the save')
    source=(ROOT/'tools/preview/loadout.html').read_text()
    stamp=json.loads((ROOT/'tools/preview/loadout-pin.json').read_text())['layout']
    page=source.replace('/*STAMP*/',stamp).replace('/*STATE*/',json.dumps(model(save)).replace('<',r'\u003c'))
    out.write_text(page,encoding='utf-8')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--save',type=Path,required=True)
    parser.add_argument('--html',type=Path,required=True)
    a=parser.parse_args()
    export(a.save,a.html)

# SGR ASSET SKILL 1
# loadout-1203@f7b9b3c70d941a1477898cb88631b3e6fcb54e021c8a2e36d51fae7daacad6d6
# Output SHA-256 58f351675cd7813410a1c62399e7a4819d10841a932af921e2657b2dee0b3eb8
# Tool Dart 3.14.4 and Python 3
# Source status source
# How Export with python3 tools/loadout.py using a verified save. Equipment changes are checkpoint-bound proposals.
# Use field-trial-1203@e2fe0f0d9a40698e01520c19986802ed2f42e523cd373df501ac123470fa07b8 [mechanics] Apply the same slots, earned equipment and point rules.
# Provides [layout] Compact player loadout, milestone decisions and attribute planner.
# See stamp.json for settings, input order and exact source hashes.
