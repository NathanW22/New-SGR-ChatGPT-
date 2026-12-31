"""Render the offline case exercise or a player-only snapshot. No save writes."""
import argparse
import json
from pathlib import Path
from campaign_save import load
from intel import advance, actions, view

ROOT = Path(__file__).resolve().parents[1]


def exercise():
    # Exercise paths use the same transition functions, with a reduced choice set.
    start = dict(context_pack=dict(loc='Corellia · Coronet'), intelligence={})
    cases,_,scene=advance(start,dict(op='open',seed='bell',theme='lease'),1)
    key=next(iter(cases))
    def branch(ledger, text, route, elapsed):
        book=ledger[key]
        v=book['public']
        node=dict(file=v, text=text, steps=[], elapsed=elapsed)
        if not route:
            return node
        menu=actions(book['job'],v)
        for op,rest in route.items():
            label,cost=menu[op]
            r=dict(start,intelligence=dict(investigations=ledger))
            after,_,s=advance(r,dict(id=key,op=op),len(book['log'])+1)
            node['steps'].append(dict(label=label,minutes=cost,
                next=branch(after,s['prose'],rest,elapsed+cost)))
        return node
    target='warranted' if cases[key]['job']['finding']=='forgery' else 'clear'
    end={}
    if target=='warranted':
        for op in reversed(['tracked','cornered','taken','remanded','closed']):
            end={op:end}
    review={'trace':{'review':{'report':{},'refer':{'evaluated':{target:end}}}}}
    return branch(cases,scene['prose'],{'original':review,'recording':{'copy':{'witness':review}}},0)


def render(data):
    template=(ROOT/'tools/preview/casebook.html').read_text()
    raw=json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(',',':')).replace('<',r'\u003c')
    return template.replace('/*PUBLIC_DATA*/',raw)


def export(save,out):
    snap=load(save)
    r=snap['records']
    out.write_text(render(dict(clock={k:r['clock_state'][k] for k in ['day','turn','local_time'] if k in r['clock_state']},loc=r['context_pack']['loc'],
                               intel=view(r),checkpoint=snap['sha256'])),encoding='utf8')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--save',type=Path)
    p.add_argument('--html',type=Path)
    args=p.parse_args()
    if args.save and args.html:
        export(args.save,args.html)
    elif not args.save and not args.html:
        (ROOT/'docs/SGR-Casebook.html').write_text(render(dict(exercise=exercise())),encoding='utf8')
    else:
        p.error('Use --save FOLDER and --html NEW_PATH together')

# SGR ASSET SKILL 1
# casebook-1180@67c37a986b81ea167e60766592026d71734229a5032be7e2f8436e22d079268a
# Output SHA-256 260c3cf7caa171581a9173380da5765b81fea512220e74f6dc50e8b1f23d0dff
# Tool Dart 3.14.4 and Python 3
# Source status source
# How Run python3 -B tools/casebook.py to build the public exercise. For a private projection pass --save DIRECTORY --html FILE.
# Use investigation-bank-1180@ba317ce0e5010c29aff62886696c1d26b1d312822ad38b8a58baec2f3e83098b [data] Read the pinned evidence definitions and stage owners.
# Provides [mechanics] Replay original and recording routes on the same case.
# See stamp.json for settings, input order and exact source hashes.
