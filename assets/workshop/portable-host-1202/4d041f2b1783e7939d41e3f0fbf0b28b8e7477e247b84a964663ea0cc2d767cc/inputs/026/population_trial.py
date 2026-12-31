"""Replay a synthetic clocked population without a model or a live campaign."""
import json
import tempfile
from pathlib import Path
from time import perf_counter

from campaign_save import atomic,commit,envelope,load
from demo_campaign import create
from ninth_berth import proposal
from social import seed
from spotlight import focus


def populate(root,count):
    create(root)
    r=load(root)['records']
    r['world_sim']['threads']={}
    for i in range(count):
        person=f'contact-{i}'
        start=7+i%12
        r['npcs']['records'].append(dict(id=person,public_name=f'Worker {i}',name=f'Worker {i}',
            public_role='Pilot',locationId='Yard '+str(i%10),
            public_contact=dict(connections=[f'contact-{(i+1)%count}'],relationship='Shared a berth on a training flight.'),
            world_schedule=[dict(start=start*60,end=(start+2)*60,activity='training')],
            dossier=dict(History=dict(objective='Earn recognition'),Progression=dict(level=1,
                **{'class':['Pilot','Medic','Engineer','Guard','Broker'][i%5]}),
                Psychology={'traits':['Patient']},Economy={'credits':100})))
    r['social']=seed(r)
    atomic(root/'campaign_state.json',envelope(r,0,{}))
    return load(root)


def jump(root,day,at='23:57'):
    change=proposal(load(root),f'jump-{day}-{at}','The shift changes.')
    for k in ('clock_state','context_pack'):
        change['records'][k].update(day=day,local_time=at)
    return commit(root,change)


def trial(count,days=30):
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp)/'trial'
        populate(root,count)
        t=perf_counter()
        after=jump(root,days+1)
        duration=perf_counter()-t
        pop=after['records']['world_sim']['journeys']
        t=perf_counter()
        shot=focus(root,after,['--host','Look up.','contact-0','contact-1'])
        query=perf_counter()-t
        if len(pop)!=count or len(shot['contacts'])!=2 or any(
            row['practice']!=days for row in pop.values()):
            raise ValueError('Population or scene scope drift')
        return dict(actors=count,days=days,projects=sum(row['completed_projects'] for row in pop.values()),
            levelled=sum(row['level']>1 for row in pop.values()),contacts=len(shot['contacts']),
            bytes=len(json.dumps(shot,ensure_ascii=False).encode()),
            commitSeconds=round(duration,3),focusSeconds=round(query,3))


if __name__=='__main__':
    print(json.dumps([trial(n) for n in (20,500)],indent=2))
