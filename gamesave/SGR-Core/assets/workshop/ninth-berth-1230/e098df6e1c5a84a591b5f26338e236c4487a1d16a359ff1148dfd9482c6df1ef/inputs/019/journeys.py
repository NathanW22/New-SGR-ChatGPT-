"""Private NPC careers. Resolve elapsed opportunities once, never from prose."""
from campaign_save import require
from progression import target
import ambitions
from world_sim import active, schedule

# Autonomous work is deliberately modest. These are NPC-owned projects,
# never a proxy for a player's mission, a plot discovery or a real contract.
PROJECTS=(
    (('pilot','courier','transport','captain'), 'Rehearse a diversion on a simulator', 'Route specialist'),
    (('medic','healer','physician'), 'Practice emergency triage', 'Triage specialist'),
    (('broker','agent','analyst','slicer'), 'Reconcile a practice dossier', 'Source analyst'),
    (('engineer','mechanic','technician'), 'Rebuild a training assembly', 'Workshop specialist'),
    (('soldier','guard','security','hunter'), 'Run a protection drill', 'Watch leader'),
    ((), 'Complete a vocational exercise', 'Skilled practitioner'),
)


def eligible(n):
    return (active(n) and not n.get('gateId') and not n.get('canon') and
            n['id'] not in ('mace_windu','san_hill','unknown_woman_92') and
            n.get('available') is not False and n.get('identity_known') is not False and
            (n.get('public_contact') or {}).get('identified') is not False)


def profile(n):
    return (n.get('dossier') or {}).get('Progression') or {}


def initial(n):
    p=profile(n)
    level=n.get('level',p.get('level'))
    xp=n.get('xp',p.get('xp',0))
    if not (type(level) is int and 1<=level<=50 and type(xp) is int and 0<=xp
            and (level==50 or xp<target(level)) and p.get('level',level)==level
            and p.get('xp',xp)==xp):
        return None
    role=str(p.get('class') or n.get('occupation') or n.get('public_role') or '').lower()
    index=next(i for i,(roles,_,_) in enumerate(PROJECTS) if not roles or any(v in role for v in roles))
    # Focus affects which private task comes next. It never settles the actual ambition.
    aim=(n.get('dossier') or {}).get('History',{}).get('objective')
    focus={'Mentor a successor':'Draft a lesson for an apprentice',
           'Pay off a debt':'Rehearse a more efficient paid shift',
           'Earn recognition':'Prepare a public demonstration',
           'Build a business':'Cost a trial commission',
           'Find a missing friend':'Practice tracing a fictional itinerary',
           'Protect family':'Practice a household evacuation'}.get(aim,'Review the last exercise for mistakes')
    return dict(level=level,xp=xp,track=index,focus=focus)


def derive(origin,practice,jobs):
    level=origin['level']
    total=250*(practice//3)+500*len(jobs)
    xp=origin['xp']+total
    ap=0
    while level<50 and xp>=target(level):
        xp-=target(level)
        level+=1
        ap+=4 if level%5==0 else 3
        if level==50:
            ap+=10
    _,project,title=PROJECTS[origin['track']]
    projects=practice//3
    project=(project,origin['focus'],'Practice a difficult variation of the last exercise',
             'Test the method against a simulated failure')[projects%4]
    achievements=[]
    if practice>=3:
        achievements.append(title)
    if practice>=12:
        achievements.append('Senior '+title.lower())
    if jobs:
        achievements.append('First commission')
    if len(jobs)>=3:
        achievements.append('Trusted contractor')
    return dict(level=level,xp=xp,level_target=target(level),earned_xp=total,earned_ap=ap,
                project=project,completed_projects=practice//3,steps=practice%3,accolades=achievements)


def verify_sheet(n,row):
    p=profile(n)
    for k in ('level','xp'):
        require(n.get(k,row[k])==p.get(k,row[k])==row[k],'Conflicting NPC progression')


def sync(n,row):
    p=profile(n)
    for k in ('level','xp'):
        if 'level' in n:
            n[k]=row[k]
        if 'level' in p:
            p[k]=row[k]


def work_period(n):
    return next(((a,b) for a,b,task in schedule(n)
                 if task.lower() in ('assignments','training','practice') and b-a>=60),None)


def advance(r,state,old,start,now,action,excluded):
    """Window endpoints come from the campaign clock. No per-minute scans."""
    careers=state.get('journeys',{})
    done={}
    paid={}
    for t in state['threads'].values():
        if t['kind']=='job' and t['status']=='completed':
            paid.setdefault(t['worker'],set()).add(t['start']+t['interval'])
    for e in reversed(state['events']):
        if e.get('action')!=action:
            break
        if e['kind']=='job':
            t=state['threads'][e['id']]
            if t.get('status')=='completed':
                done.setdefault(t['worker'],set()).add(e['id'])
    for n in r['npcs']['records']:
        who=n['id']
        prior=old.get(who)
        row=careers.get(who)
        if row:
            verify_sheet(n,row)
            ambitions.check(n,row)
        if not prior or not eligible(prior) or not eligible(n) or who in excluded:
            if row:
                row.pop('since',None)
            continue
        origin=row['origin'] if row else initial(prior)
        if origin is None:
            continue
        period=work_period(n)
        same=period and period==work_period(prior)
        if not row and not same and who not in done:
            continue
        new_track=not row
        if not row:
            row=dict(origin=origin,practice=0,jobs=[],**derive(origin,0,[]))
            verify_sheet(n,row)
            careers[who]=row
        if 'foundation' not in row:
            row['foundation']=ambitions.foundation(prior,row)
            if new_track:
                ambitions.pin_exercise(who,row['foundation'])
            ambitions.apply(n,row)
        elif ambitions.motive(n)!=row['foundation']['aim']:
            # A confirmed objective change supersedes the prior track without resetting earned levels.
            base=row['foundation']
            base.update(previous=base['aim'],aim=ambitions.motive(n),
                        projects=row['completed_projects'],contracts=len(row['jobs']))
            ambitions.pin_exercise(who,base)
            row.pop('since',None)
            same=False
        before=row['practice'],len(row['jobs'])
        if same:
            a,b=period
            if row.get('window')!=[a,b]:
                row.pop('since',None)
            row['window']=[a,b]
            since=row.setdefault('since',start)
            # Only whole windows, one per game day. A paid job replaces that window.
            first=max((since-a+1439)//1440,(start-b)//1440+1)
            last=(now-b)//1440
            if last>=first:
                occupied=paid.get(who,())
                busy={at//1440 for at in occupied if first<=at//1440<=last and a<=at%1440<b}
                row['practice']+=last-first+1-len(busy)
        else:
            row.pop('since',None)
        row['jobs']=sorted(set(row['jobs'])|done.get(who,set()))
        if before!=(row['practice'],len(row['jobs'])):
            row.update(derive(origin,row['practice'],row['jobs']))
            sync(n,row)
            ambitions.apply(n,row)
    if careers:
        state['journeys']=careers


def validate(r):
    state=r['world_sim']
    people={n['id']:n for n in r['npcs']['records']}
    for job in state['threads'].values():
        if 'runner_up' in job:
            require(job['kind']=='job' and job['status']=='completed' and job['runner_up'] in people and
                    job['runner_up'] not in (job['payer'],job['worker']),'Invalid competing application')
    for who,row in state.get('journeys',{}).items():
        if who in people:
            ambitions.check(people[who],row)
        require(who in people and type(row['practice']) is int and row['practice']>=0
                and row.get('since',0)<=state['cursor'] and row['jobs']==sorted(set(row['jobs'])),
                'Bad NPC career')
        for key in row['jobs']:
            job=state['threads'].get(key,{})
            require(job.get('kind')=='job' and job.get('status')=='completed' and job.get('worker')==who,
                    'Unverified NPC commission')
        for k,v in derive(row['origin'],row['practice'],row['jobs']).items():
            require(row.get(k)==v,'NPC achievement drift')
        verify_sheet(people[who],row)


def outlook(r,who):
    row=r.get('world_sim',{}).get('journeys',{}).get(who)
    if not row:
        return {}
    detail=ambitions.inspect(r,who)
    if 'plan' not in detail:
        return {}
    return {'plan':detail['plan'],'points':detail['points'],**{k:row[k] for k in ('level','xp','level_target','earned_ap','project','steps','completed_projects','accolades')}}
