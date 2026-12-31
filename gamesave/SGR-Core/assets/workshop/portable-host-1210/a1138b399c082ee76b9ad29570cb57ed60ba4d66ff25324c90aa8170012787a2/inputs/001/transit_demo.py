"""Travel rehearsal built only from disposable campaign transactions."""
from pathlib import Path
from tempfile import TemporaryDirectory

from campaign_save import commit, load
from decision import elapse
from ninth_berth import proposal
from pursuits import exercise, hook, opportunities


def scene(s, elapsed=0, *, changes=None, cast=False, correction=False):
    p=proposal(s,'platform-'+str(s['revision']),'A departure bell sounds above the turnstiles.')
    for field in ('clock_state','context_pack'):
        elapse(p['records'][field],elapsed)
    if changes:
        p['world_updates']=dict(transit=changes)
    if cast:
        ctx=p['records']['context_pack']
        ctx.update(scene_cast=['dispatcher'],cast_turn=ctx['turn'])
    if correction:
        p['social_updates']=[dict(op='retract',id='withdraw',witness='dispatcher',
                                  origin='watch',share=False)]
    return p


def passage(key,origin,to,mode='walk'):
    return dict(id=key,origin=origin,to=to,mode=mode,riders=['dispatcher'],open=True)


def setup(root,goal='OPPOSE_PC'):
    s=exercise(root,goal=goal)
    here=s['records']['context_pack']['loc']
    out=passage('outbound',here,'Mail depot')
    back=passage('return','Mail depot',here)
    trip=dict(id='night-run',actor='dispatcher',to='Mail depot',purpose='work')
    s=commit(root,scene(s,changes=dict(passages=[out,back],trips=[trip])))
    return commit(root,scene(s,30)),back


def demo():
    results=[]
    with TemporaryDirectory() as tmp:
        for name in ('meet','closure','corrected','missed'):
            root=Path(tmp)/name
            s,back=setup(root)
            s=commit(root,scene(s,12))
            if name=='closure':
                s=commit(root,scene(s,changes=dict(passages=[dict(back,open=False)])))
            p=scene(s,38,correction=name=='corrected')
            preview=commit(root,p,preview=True)
            if s!=load(root) or preview!=commit(root,p) or preview!=commit(root,p):
                raise ValueError('Transit preview changed on replay')
            s=preview
            openings=opportunities(s['records'])
            if name=='meet':
                s=commit(root,scene(s,1,cast=True))
            elif name=='missed':
                s=commit(root,scene(s,30))
            w=s['records']['world_sim']
            results.append(dict(branch=name,lead=w['pursuits']['dispatcher']['state'],
                                arrivals=sum(e['kind']=='arrival' for e in w['events']),
                                openings=openings,cue=hook(s['records'],'dispatcher')))
    return dict(disposable=True,branches=results)

