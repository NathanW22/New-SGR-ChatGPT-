"""Private career plans and simultaneous hiring. Never narrate unobserved outcomes."""
import hashlib
import json
from pathlib import Path
from collections import Counter, defaultdict
from campaign_save import require

# These are bounded exercises. The story objective remains a lock on the source sheet.
# The ordering is meaningful for the personal project queue.
PATHS = {
    'Build a business': ('Cost a pilot order', 'Estimate break-even volume', 'Draft a supplier fallback'),
    'Master a discipline': ('Isolate a weak technique', 'Repeat it under time pressure', 'Run a blind proficiency test'),
    'Protect family': ('Map evacuation routes', 'Run a blackout drill', 'Rehearse a failed rendezvous'),
    'Discover lost knowledge': ('Index practice fragments', 'Compare contradictory copies', 'Build a translation key'),
    'Earn recognition': ('Rehearse a demonstration', 'Prepare a portfolio', 'Practice answering objections'),
    'Pay off a debt': ('Review expenses', 'Draft an installment budget', 'Test a reduced-income plan'),
    'Find a missing friend': ('Rehearse a trace on invented records', 'Test a false lead', 'Practice a discreet inquiry'),
    'Secure a home': ('Compare sample leases', 'Model a deposit plan', 'Check a mock housing contract'),
    'Explore distant worlds': ('Chart a simulated jump', 'Model a fuel shortage', 'Plot an emergency return'),
    'Mentor a successor': ('Draft an introductory lesson', 'Design a supervised drill', 'Prepare a final assessment'),
    'Expose corruption': ('Audit a practice ledger', 'Test a false allegation', 'Rehearse witness protection'),
    'Retire peacefully': ('Review recurring costs', 'Price a reduced workload', 'Design a handover checklist'),
}
GENERAL = ('Practice a core technique', 'Identify a recurring error', 'Retest under pressure')
INCOME = {'Build a business','Pay off a debt','Secure a home','Retire peacefully'}
PRIORITIES = ('AGI SEN STM','INT SEN STM','SEN INT AGI','INT AGI STM','STM STR VIT','INT STM SEN')
LONG = {'AGI':'agility','SEN':'perception','STM':'endurance','INT':'intelligence','STR':'strength','VIT':'vitality'}


EXERCISES={r['id']:r for r in json.loads(
    (Path(__file__).resolve().parents[1]/'assets/career_exercises.json').read_bytes())['rows']}


def pin_exercise(who,base):
    # Only a new project track can draw a variant. Old saves retain their sequence.
    base.pop('exercise',None)
    aim=base['aim']
    candidates=[None]+sorted(k for k,v in EXERCISES.items() if v['aim']==aim)
    seed=hashlib.sha256(json.dumps([who,aim]).encode()).digest()
    pick=candidates[int.from_bytes(seed[:8],'big')%len(candidates)]
    if pick:
        base['exercise']=pick


def motive(n):
    sheet=n.get('dossier') or {}
    for value in ((sheet.get('History') or {}).get('objective'),
                  (sheet.get('Psychology') or {}).get('ambition')):
        if isinstance(value,str) and value.strip() and len(value)<=240:
            return value
    return 'Professional development'


def foundation(n,row):
    # Record values before spending. Never manufacture an attribute or spend old banked AP twice.
    attrs=n.get('attributes') or {}
    keys=PRIORITIES[row['origin']['track']].split()
    stats={}
    for key in keys:
        present=[k for k in (key,LONG[key]) if k in attrs]
        if len(present)==1:
            k=present[0]
            if type(attrs[k]) is int and 0<=attrs[k]<=100:
                stats[k]=attrs[k]
    return dict(aim=motive(n),stats=stats,order=list(stats),bank=row['earned_ap'],
                projects=row['completed_projects'],contracts=len(row['jobs']))


def allocation(base,earned):
    remaining=earned-base['bank']
    require(remaining>=0,'NPC career lost previously earned points')
    spent=Counter()
    while remaining:
        choices=[k for k in base['order'] if base['stats'][k]+spent[k]<100]
        if not choices:
            break
        for key in choices:
            if remaining:
                spent[key]+=1
                remaining-=1
    return dict(invested=dict(spent),banked=base['bank']+remaining)


def apply(n,row):
    base=row['foundation']
    points=allocation(base,row['earned_ap'])
    for key,value in base['stats'].items():
        n['attributes'][key]=value+points['invested'].get(key,0)
    row['allocation']=points


def check(n,row):
    if 'foundation' not in row:
        require('allocation' not in row,'Missing NPC baseline')
        return  # Untouched pre-1.15 careers can be loaded without migration writes.
    base=row['foundation']
    if 'exercise' in base and EXERCISES.get(base['exercise'],{}).get('aim')!=base['aim']:
        raise ValueError('Exercise must match the saved objective')
    require(0<=base['projects']<=row['completed_projects'] and 0<=base['contracts']<=len(row['jobs'])
            and 0<=base['bank']<=row['earned_ap'] and len(base['order'])==len(set(base['order']))
            and set(base['order'])==set(base['stats']),'Invalid career baseline')
    order=PRIORITIES[row['origin']['track']].split()
    require(all(k in order or k in [LONG[x] for x in order] for k in base['order']) and
            all(type(v) is int and 0<=v<=100 for v in base['stats'].values()),'Invalid NPC attributes')
    expected=allocation(base,row['earned_ap'])
    require(expected==row.get('allocation'),'Unbalanced NPC advancement')
    for key,value in base['stats'].items():
        require((n.get('attributes') or {}).get(key)==value+expected['invested'].get(key,0),
                'NPC attribute drift')


def agenda(row,losses=0):
    base=row.get('foundation')
    if not base:
        return {}
    aim=base['aim']
    completed=row['completed_projects']-base['projects']
    paid=len(row['jobs'])-base['contracts']
    sequence=EXERCISES[base['exercise']]['steps'] if 'exercise' in base else PATHS.get(aim,GENERAL)
    step=completed%len(sequence)
    # Never treat a budget projection or practice scenario as a real-world success.
    next_task=sequence[step]
    state='in practice'
    if 'since' not in row:
        state='practice paused'
    elif losses>=2:
        state='seeking another employer'
    elif aim in INCOME and not paid:
        state='seeking funded work'
    elif paid:
        state='building a work record'
    return dict(aim=aim,next=next_task,status=state,finished=completed,
                replaced=base.get('previous'),
                previous=sequence[step-1] if completed else None,
                portfolios=completed//len(sequence),commissions=paid)


def record(threads):
    """Rebuild professional ties from receipts. Never create public social memories."""
    work=Counter()
    defeats=Counter()
    avoided=defaultdict(Counter)
    jobs=sorted((t for t in threads.values() if t['kind']=='job' and t['status']=='completed'),
                key=lambda t:(t['start']+t['interval'],t['id']))
    for t in jobs:
        payer,worker=t['payer'],t['worker']
        work[payer,worker]+=1
        avoided[worker].pop(payer,None)
        if 'runner_up' in t:
            other=t['runner_up']
            defeats[other,worker]+=1
            avoided[other][payer]+=1
    return work,defeats,avoided


def cooperation(social):
    """Two people must independently back each other. A later rupture breaks that direction."""
    support=set()
    events=(e for e in social.get('events',{}).values() if e.get('kind')=='interaction')
    for e in sorted(events,key=lambda v:(v['turn'],v['sequence'])):
        pair=e['actor'],e['other']
        if e['response']=='BACKED_UP':
            support.add(pair)
        elif e['response'] in ('CONFIDENCE_BROKEN','OUTMANEUVERED','SET_LIMIT'):
            support.discard(pair)
    return {(a,b) for a,b in support if (b,a) in support and
            social['actors'].get(a,{}).get('reliability',{}).get(b,0)>-2 and
            social['actors'].get(b,{}).get('reliability',{}).get(a,0)>-2}


def membership(n):
    f=(n.get('dossier') or {}).get('Faction') or {}
    key=n.get('faction')
    if (isinstance(key,str) and key and key.upper() not in ('NONE','INDEPENDENT','UNAFFILIATED')
            and f.get('stage')=='Full member' and f.get('affiliation') and
            f['affiliation']==f.get('publicAllegiance')):
        return key


def connections(state,ids,social=None):
    work,defeats,_=record(state['threads'])
    support=cooperation(social or {})
    for x,y in sorted(support):
        if x<y and x in ids and y in ids:
            shared=work[x,y]+work[y,x]
            yield dict(source=x,contact=y,basis='working alliance' if shared>=2 else 'mutual support',
                       occasions=shared)
    for count,pairs,kind in [(2,defeats,'professional rivalry'),(2,work,'repeat partnership')]:
        for (a,b),n in sorted(pairs.items()):
            if a in ids and b in ids and n>=count:
                yield dict(source=a,contact=b,basis=kind,occasions=n)


def inspect(r,who):
    from journeys import eligible,initial,work_period,derive
    people={n['id']:n for n in r['npcs']['records']}
    require(who in people,'Use an existing NPC ID')
    n=people[who]
    if not eligible(n) or initial(n) is None:
        return dict(status='unavailable')
    state=r.get('world_sim',{})
    row=state.get('journeys',{}).get(who)
    if not row:
        row=dict(origin=initial(n),jobs=[],**derive(initial(n),0,[]))
    saved='foundation' in row
    if not saved:
        row=dict(row,foundation=foundation(n,row))
    _,_,avoided=record(state.get('threads',{}))
    plan=agenda(row,max(avoided[who].values(),default=0))
    if not saved:
        plan['status']='awaiting eligible shift' if work_period(n) else 'no practice schedule'
    faction=membership(n)
    if faction:
        count=sum(state['threads'][k].get('shared_faction')==faction for k in row['jobs'])
        if count>=3:
            plan['review']='Eligible for a faction service review'
    return dict(saved=saved,plan=plan,points=row.get('allocation',dict(banked=row['earned_ap'],invested={})),
                level=row['level'],xp=row['xp'],accolades=row['accolades'])


def settle(batch,when,state,profiles,old,excluded,local_ids,completed,actors,blocked,history,support):
    """One proposal per worker per round. Commit only funded matches from a common snapshot."""
    from world_sim import accounts,active,schedule
    _,_,avoided=history
    funds={}
    options=defaultdict(list)
    offers={}
    results={}
    def local(person,location):
        return (active(person) and not person.get('canon') and not person.get('gateId')
                and person.get('available') is not False and person.get('identity_known') is not False
                and (person.get('public_contact') or {}).get('identified') is not False
                and person.get('locationId',person.get('location'))==location)

    for key in sorted(batch):
        t=state['threads'][key]
        p,place=t['payer'],t['location']
        if not (local(profiles.get(p),place) and local(old.get(p),place) and accounts(profiles[p])
                and p not in excluded):
            results[key]='unfunded'
            continue
        funds.setdefault(p,accounts(profiles[p])[0]['credits'])
        if funds[p]<t['pay']:
            results[key]='unfunded'
            continue
        offers[key]=t
        for who in local_ids.get(place,[]):
            n=old.get(who)
            if (who==p or who in excluded or (p,who) in blocked or (who,p) in blocked
                    or not local(n,place) or not local(profiles[who],place) or not accounts(profiles[who])):
                continue
            if not all(any(a<=when%1440<b and task==t['activity'] for a,b,task in schedule(x))
                       for x in (n,profiles[who])):
                continue
            confidence=actors.get(who,{}).get('reliability',{}).get(p,0)
            if confidence<=-2:
                continue
            traits=(n.get('dossier') or {}).get('Psychology',{}).get('traits',[])
            aim=motive(n)
            fit=t['trait'] in traits
            trust=state['trust'].get(p,{}).get(who,0)
            allied=(p,who) in support
            rank=(-int(fit),-int(allied),-trust,-confidence,-min(3,completed.get(who,0)),
                  -int(aim in INCOME or aim=='Earn recognition'),who)
            # A repeatedly unsuccessful applicant will try another desk first.
            preference=(avoided[who][p]>=2,-confidence,-int(allied),
                        -t['pay'] if aim in INCOME else -int(fit),-trust,-t['pay'],key)
            options[who].append((preference,rank))

    waiting={w:sorted(choices,reverse=True) for w,choices in options.items()}
    awards={}
    while offers and waiting:
        bids=defaultdict(list)
        for w,choices in waiting.items():
            while choices:
                pref,rank=choices.pop()
                if pref[-1] in offers:
                    bids[pref[-1]].append(rank)
                    break
        if not bids:
            break
        for key in sorted(bids):
            t=offers.pop(key)
            p=t['payer']
            if funds[p]<t['pay']:
                results[key]='unfunded'
                continue
            ranks=sorted(bids[key])
            who=ranks[0][-1]
            waiting.pop(who)
            funds[p]-=t['pay']
            awards[key]=(who,ranks[1][-1] if len(ranks)>1 else None)
    for key,t in offers.items():
        results[key]='unfunded' if funds[t['payer']]<t['pay'] else 'unfilled'
    for key,status in results.items():
        state['threads'][key]['status']=status
    rejected=set()
    for key,(worker,other) in sorted(awards.items()):
        t=state['threads'][key]
        p=t['payer']
        for cid,amount in ((p,-t['pay']),(worker,t['pay'])):
            for wallet in accounts(profiles[cid]):
                wallet['credits']+=amount
        completed[worker]=completed.get(worker,0)+1
        ties=state['trust'].setdefault(p,{})
        ties[worker]=min(10,ties.get(worker,0)+1)
        t.update(status='completed',worker=worker,step=1)
        faction=membership(old[p])
        if faction and all(membership(x)==faction for x in (profiles[p],old[worker],profiles[worker])):
            t['shared_faction']=faction
        avoided[worker].pop(p,None)
        if other and other in waiting and other not in rejected:
            rejected.add(other)
            t['runner_up']=other
            avoided[other][p]+=1
        results[key]=t['outcome']
    return results


def offer(r,locks):
    """Prepare one optional commission from explicit payer, duration and job facts."""
    from journeys import eligible
    from world_sim import accounts,register,minute
    require(isinstance(locks,dict) and set(locks)=={'id','payer','pay','activity','interval','trait','outcome'}
            and isinstance(locks['payer'],str),'Supply the complete commission terms')
    payer=next((p for p in r['npcs']['records'] if p['id']==locks['payer']),None)
    require(payer and eligible(payer) and accounts(payer),'Choose an eligible NPC employer')
    entry=dict(locks,kind='job',location=payer.get('locationId',payer.get('location')))
    register(entry,minute(r['clock_state']))
    require(entry['id'] not in r.get('world_sim',{}).get('threads',{}),'Duplicate job ID')
    require(accounts(payer)[0]['credits']>=entry['pay'],'Insufficient budget')
    return dict(world_updates=dict(register=[entry]))


def demo():
    """Two losses change a pilot's choice of employer. All state lives in a temporary folder."""
    from pathlib import Path
    from tempfile import TemporaryDirectory
    from population_trial import populate,jump
    from campaign_save import atomic,envelope,load,commit
    from ninth_berth import proposal
    with TemporaryDirectory() as directory:
        root=Path(directory)/'practice'
        r=populate(root,4)['records']
        for index,n in enumerate(r['npcs']['records'][1:]):
            n['locationId']='Berth Six'
            n['attributes']={'INT':12,'SEN':13,'AGI':10,'STM':12}
            n['dossier']['History']['objective']='Pay off a debt'
            n['world_schedule']=[dict(start=480,end=720,activity='training' if index>=2 else 'office')]
        atomic(root/'campaign_state.json',envelope(r,0,{}))
        jobs=[]
        for key,payer,delay,pay in [('a',0,543,20),('b',0,1983,20),
                                    ('c',0,3423,25),('d',1,3423,15)]:
            terms=dict(id=key,payer='contact-'+str(payer),interval=delay,pay=pay,
                       activity='training',trait='Patient',outcome='The simulator was calibrated.')
            jobs.extend(offer(r,terms)['world_updates']['register'])
        p=proposal(load(root),'open-desks','Two training desks open.')
        p['world_updates']=dict(register=jobs)
        commit(root,p)
        before=jump(root,3)['records']
        after=jump(root,4)['records']
        state=after['world_sim']
        return dict(practice=True,afterTwoLosses=inspect(before,'contact-3')['plan'],
                    assignments={k:j['worker'] for k,j in state['threads'].items()},
                    ties=list(connections(state,{'contact-'+str(i) for i in range(4)})),
                    totalCredits=sum(n['dossier']['Economy']['credits'] for n in after['npcs']['records'][1:]))
