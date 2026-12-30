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
# loadout-1120@4ea73bfb15f0ea350cc4db2ff21c4af30a32c19da600f735a7a61be193937029
# Output SHA-256 5e1b0eb5670a29aea8346d54a1ead4c1df3141d12607d759ab493a43d0f997b2
# Tool Dart 3.14.4 and Python 3
# Source status source
# How Export with python3 tools/loadout.py using a verified save. Equipment changes are checkpoint-bound proposals.
# Use field-trial-1120@fe93ffc457d294cfdc03e8d8848ba542c1bdc8416efa80b2045930417bf2cea9 [mechanics] Apply the same slots, earned equipment and point rules.
# Provides [layout] Compact player loadout, milestone decisions and attribute planner.
# See stamp.json for settings, input order and exact source hashes.
