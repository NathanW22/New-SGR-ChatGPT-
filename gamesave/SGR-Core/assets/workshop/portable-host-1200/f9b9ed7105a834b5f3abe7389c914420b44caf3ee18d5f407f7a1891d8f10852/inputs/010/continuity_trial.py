"""Replay one seeded year with and without host changes. Synthetic saves only."""
import argparse
from ambitions import PATHS
import json
import random
import subprocess
import tempfile
from pathlib import Path
from campaign_handoff import export,restore,resume
from campaign_save import load,commit,atomic,project,envelope,SNAPSHOT
from flight import seed as seed_flight
from local_host import command
from ninth_berth import proposal
from population_trial import populate
from recovery import inspect


def check(ok,label):
    if not ok:
        raise AssertionError(label)


def run(root,seed,count,days,interrupt):
    rng=random.Random(seed)
    source=root/'origin'
    records=populate(source,count)['records']
    motives=sorted(PATHS)
    for person in records['npcs']['records'][1:]:
        person['dossier']['History']['objective']=rng.choice(motives)
    records['inventory']['assets']=['Courier ship']
    records['flight']=seed_flight(records)
    snapshot=envelope(records,0,{})
    atomic(source/SNAPSHOT,snapshot)
    project(source,snapshot)
    draft=json.loads(subprocess.check_output(command('story_forge')+['--host','--save',str(source)],
                    input=json.dumps(dict(seed=str(seed))).encode()))
    op=draft['bridges']['world_updates']['register'][0]
    check(op['location']==records['context_pack']['loc'],'Location lock')
    check(op['faction']==draft['private']['pressure']['proposedAuthority'],'Authority lock')
    turns=min(12,days)
    for i in range(turns+1):
        start=load(source)
        action=proposal(start,'year-'+str(i),'The duty roster changes.')
        if i==0:
            action['world_updates']=dict(register=[op])
            action['appearance_updates']={'dispatcher':dict(observed=True,visual=dict(condition='Rain-soaked'))}
        for k in ('clock_state','context_pack'):
            action['records'][k]['day']=1+i*days//turns
        if i in (0,turns):
            expected=commit(source,action,preview=True)
            check(load(source)==start,'Preview wrote data')
        snapshot=commit(source,action)
        if i in (0,turns):
            check(snapshot==expected,'Preview drift')
        if interrupt and i in (1,turns//2,turns):
            prior=resume(source)
            exchange=root/f'exchange-{i}.zip'
            export(source,exchange)
            target=root/f'linked-{i}'
            restore(exchange,target)
            check(load(target)==snapshot and resume(target)==prior,'Host transfer drift')
            check((source/'ui/ui_state.json').read_bytes()==(target/'ui/ui_state.json').read_bytes(),'Layout drift')
            check(commit(target,action)==snapshot,'Retry drift')
            source=target
    data=snapshot['records']
    journeys=data['world_sim']['journeys']
    check(len(journeys)==count and all(row['practice']==days for row in journeys.values()),'Lost practice')
    check(data['world_sim']['threads'][op['id']]['step']==len(op['stages']),'Offscreen event stalled')
    check(inspect(source)['status']=='healthy','Incomplete projection')
    check(len(resume(source)['choices'])==6 and resume(source)['custom_input'],'Decision drift')
    return dict(checkpoint=snapshot['sha256'],turns=snapshot['revision'],actors=len(journeys),days=days,
                projects=sum(j['completed_projects'] for j in journeys.values()),
                levelled=sum(j['level']>1 for j in journeys.values()))


def trial(seed=118,count=500,days=365):
    check(count>=2 and days>=4,'Use at least two actors and four days')
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder)
        uninterrupted=run(root/'baseline',seed,count,days,False)
        resumed=run(root/'resumed',seed,count,days,True)
        check(uninterrupted==resumed,'Seeded campaign drift')
        return dict(seed=seed,exchanges=3,**resumed)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--seed',type=int,default=118)
    cli.add_argument('--actors',type=int,default=500)
    cli.add_argument('--days',type=int,default=365)
    args=cli.parse_args()
    print(json.dumps(trial(args.seed,args.actors,args.days),indent=2))
