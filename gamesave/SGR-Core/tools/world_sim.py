"""Deterministic folder campaign clocks. No wall clock reads or background writes."""
import copy
import re
from campaign_save import require

PHASES = ('Flickering','Unstable','Critical','Breach imminent')
KINDS = {
    'gate': {'rank'},
    'operation': {'faction','stages'},
    'rumor': {'source','claim','route','ttl'},
    'job': {'payer','pay','activity','trait','outcome'}
}


def time_of_day(text, end=False):
    if end and text=='24:00':
        return 1440
    require(isinstance(text,str) and re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',text),
            'Use local time HH:MM')
    h,m=map(int,text.split(':'))
    return h*60+m


def minute(clock):
    return clock['day']*1440+time_of_day(clock['local_time'])


def schedule(npc):
    """An explicit preview schedule overrides the generated dossier schedule."""
    rows=npc.get('world_schedule')
    if rows is None:
        rows=[]
        for activity,periods in (npc.get('dossier') or {}).get('Schedule',{}).items():
            require(isinstance(periods,str),'Invalid shift hours')
            for interval in periods.split(';'):
                left,right=re.split(r'\s*[-–]\s*',interval.strip())
                a,b=time_of_day(left),time_of_day(right,True)
                if b<a:
                    rows.append(dict(start=a,end=1440,activity=activity))
                    a=0
                    if not b:
                        continue
                rows.append(dict(start=a,end=b,activity=activity))
    require(isinstance(rows,list),'Invalid world schedule')
    slots=[]
    for row in rows:
        a,b,task=row['start'],row['end'],row['activity']
        require(type(a) is int and type(b) is int and 0<=a<b<=1440 and
                isinstance(task,str) and task.strip(),'Invalid shift')
        require(all(b<=l or a>=r for l,r,_ in slots),'Overlapping schedule')
        slots.append((a,b,task))
    return sorted(slots)


def active(n):
    excluded=('dead','retired','defeated','incapacitated','missing','captured')
    return (n and n.get('alive') is not False and n.get('status') not in excluded
            and (n.get('state') or {}).get('status') not in excluded)


def register(entry,now):
    require(isinstance(entry,dict),'Invalid thread')
    kind=entry.get('kind')
    require(kind in KINDS and set(entry)==KINDS[kind]|{'id','kind','location','interval'},
            'Invalid thread fields')
    for key in set(entry)-{'stages','route','interval','pay','ttl'}:
        require(isinstance(entry[key],str) and 0<len(entry[key].strip())<=320,'Invalid '+key)
    for key in {'pay','interval','ttl'} & set(entry):
        require(type(entry[key]) is int and 0<entry[key]<=1000000,'Invalid '+key)
    if kind in ('rumor','operation'):
        stages=entry['route' if kind=='rumor' else 'stages']
        require(isinstance(stages,list) and 1<=len(stages)<=32 and
                all(isinstance(x,str) and 0<len(x.strip())<=320 for x in stages),'Invalid stages')
        if kind=='rumor':
            require(len(set(stages+[entry['location']]))==len(stages)+1,'Circular route')
    if kind=='gate':
        require(entry['rank'] in ('E','D','C','B','A','S','EX'),'Unknown Gate rank')
    return dict(copy.deepcopy(entry),start=now,step=0,status='active')


def accounts(npc):
    fields=[v for v in (npc,(npc.get('dossier') or {}).get('Economy')) if v and 'credits' in v]
    if not fields:
        return []
    require(all(type(x['credits']) is int and x['credits']>=0 and
                x['credits']==fields[0]['credits'] for x in fields),'Conflicting NPC credits')
    return fields


def job(thread,when,state,profiles,old,occupied,local_ids,completed,actors):
    """Resolve a funded, local assignment once, using only pre-existing participants."""
    payer=thread['payer']
    def local(n):
        return (active(n) and not n.get('gateId') and not n.get('canon')
                and n.get('locationId',n.get('location'))==thread['location'])
    def eligible(key):
        return local(profiles.get(key)) and local(old.get(key)) and accounts(profiles[key])
    pay=thread['pay']
    if not eligible(payer) or accounts(profiles[payer])[0]['credits']<pay:
        thread['status']='unfunded'
        return 'unfunded'
    candidates=[]
    for key in local_ids:
        if (key==payer or (key,when) in occupied or not eligible(key)
                or profiles[key].get('available') is False or old[key].get('available') is False):
            continue
        if not all(any(a<=when%1440<b and task==thread['activity'] for a,b,task in schedule(n))
                   for n in [old[key],profiles[key]]):
            continue
        traits=(old[key].get('dossier') or {}).get('Psychology',{}).get('traits',[])
        trust=state['trust'].get(payer,{}).get(key,0)
        # The employer's preference and the worker's willingness are directional.
        confidence=actors.get(key,{}).get('reliability',{}).get(payer,0)
        if confidence<=-2:
            continue
        aim=(old[key].get('dossier') or {}).get('History',{}).get('objective')
        eager=aim in ('Pay off a debt','Earn recognition','Build a business')
        candidates.append((-(thread['trait'] in traits),-trust,-confidence,
                           -min(3,completed.get(key,0)),-int(eager),key))
    if not candidates:
        thread['status']='unfilled'
        return 'unfilled'
    worker=min(candidates)[-1]
    occupied.add((worker,when))
    completed[worker]=completed.get(worker,0)+1
    for cid,amount in ((payer,-pay),(worker,pay)):
        for wallet in accounts(profiles[cid]):
            wallet['credits']+=amount
    ties=state['trust'].setdefault(payer,{})
    ties[worker]=min(10,ties.get(worker,0)+1)
    thread.update(status='completed',worker=worker,step=1)
    return thread['outcome']


def observation(t,loc):
    kind,i=t['kind'],t['step']
    allowed=[t['location']]
    if kind=='rumor':
        allowed+=t['route'][:i]
    require(loc in allowed and t['status'] not in ('stopped','expired'),'No accessible report')
    if kind=='rumor':
        return 'Unverified · '+t['claim']
    if kind=='gate':
        return 'Rank '+t['rank']+' Gate · '+PHASES[i]
    require(i>0,'No observable result')
    return t['outcome'] if kind=='job' else t['stages'][i-1]


def advance(records,previous=None,before=None,*,updates=None,prior_npcs=None,action='start',excluded=(),actors=None):
    """Mutates only the proposal's private NPC copy for actual settled jobs."""
    now=minute(records['clock_state'])
    start=minute(before) if before else now
    require(now>=start,'World clock cannot run backwards')
    state=copy.deepcopy(previous or {'schema':1,'cursor':start,'activities':{},'events':[]})
    require(state['schema']==1 and state['cursor']<=start,'Invalid world cursor')
    threads=state.setdefault('threads',{})
    state.setdefault('trust',{})
    reports=state.setdefault('reports',[])
    updates={} if updates is None else updates
    require(isinstance(updates,dict) and set(updates)<={'register','stop','observe'},'Invalid world updates')
    for k,values in updates.items():
        require(isinstance(values,list) and (k=='register' or
                all(isinstance(x,str) for x in values) and len(set(values))==len(values)),'Invalid world list')
    def log(when,key,result):
        state['events'].append(dict(kind=threads[key]['kind'],id=key,minute=when,result=result,action=action))
    if state['cursor']<start:
        # Pause clocks through gaps instead of inventing retroactive outcomes.
        gap=start-state['cursor']
        for t in threads.values():
            if t['status']=='active':
                t['start']+=gap
        state['events'].append({'kind':'coverage_gap','from':state['cursor'],'to':start})
    profiles={n['id']:n for n in records['npcs'].get('records',[])}
    old={n['id']:n for n in (prior_npcs or {}).get('records',[])}
    if state['cursor']<start:
        for career in state.get('journeys',{}).values():
            career.pop('since',None)
    pending=[]
    for key,t in threads.items():
        if t['status']!='active':
            continue
        kind=t['kind']
        stages={'gate':PHASES[1:],'job':['settle'],'rumor':t.get('route'),'operation':t.get('stages')}[kind]
        expiration=t['start']+t['ttl'] if kind=='rumor' else None
        for i in range(t['step'],len(stages)):
            due=t['start']+(i+1)*t['interval']
            if due>now or expiration is not None and due>=expiration:
                break
            pending.append((due,key,stages[i],len(stages)))
        if expiration is not None and expiration<=now:
            pending.append((expiration,key,'expired',0))
    local_ids,completed={},{}
    if any(threads[key]['kind']=='job' for _,key,_,_ in pending):
        for who,npc in profiles.items():
            place=npc.get('locationId',npc.get('location'))
            if isinstance(place,str):
                local_ids.setdefault(place,[]).append(who)
        for t in threads.values():
            if t['kind']=='job' and t['status']=='completed':
                completed[t['worker']]=completed.get(t['worker'],0)+1
    occupied={(who,due) for due,key,_,_ in pending if threads[key]['kind']=='job' for who in excluded}
    for due,key,result,total in sorted(pending):
        t=threads[key]
        if not total:
            t['status']='expired'
        elif t['kind']=='job':
            result=job(t,due,state,profiles,old,occupied,
                       local_ids.get(t['location'],[]),completed,actors or {})
        else:
            t['step']+=1
            if t['step']==total and t['kind']!='rumor':
                t['status']='critical' if t['kind']=='gate' else 'completed'
        log(due,key,result)
    for key in updates.get('stop',[]):
        require(key in threads and threads[key]['status'] in ('active','critical'),'Cannot stop this thread')
        threads[key]['status']='stopped'
        log(now,key,'stopped')
    for entry in updates.get('register',[]):
        t=register(entry,now)
        key=t['id']
        require(key not in threads,'Reused world ID')
        if t['kind']=='job':
            require(t['payer'] in profiles,'Missing employer')
        threads[key]=t
        log(now,key,'registered')
    for key in updates.get('observe',[]):
        require(key in threads,'Unknown thread')
        message=observation(threads[key],records['context_pack']['loc'])
        if not any(r['id']==key and r['message']==message for r in reports):
            reports.append(dict(id=key,message=message,minute=now,action=action))
    current={}
    for cid,npc in profiles.items():
        if not active(npc):
            continue
        for a,b,task in schedule(npc):
            if a<=now%1440<b:
                current[cid]=task
                if state['activities'].get(cid)!=task:
                    state['events'].append(dict(kind='scheduled_intention',npc=cid,minute=now,
                                                activity=task,action=action))
    from journeys import advance as careers
    careers(records,state,old,start,now,action,set(excluded))
    state.update(cursor=now,activities=current)
    return state


def public_reports(state):
    return [f"Day {r['minute']//1440} · {r['minute']%1440//60:02}:{r['minute']%60:02} · {r['message']}"
            for r in state.get('reports',[])[-12:]]
