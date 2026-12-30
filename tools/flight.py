"""Linked voyages. The campaign host confirms the berth, route and crew before departure."""
import argparse
import copy
import hashlib
import json
from pathlib import Path

from campaign_save import load, require
from world_sim import active, minute, accounts

ROLES = ('pilot','navigator','engineer')
# Base minutes at class 3, fuel, port tariff
BANDS = {'system':(180,6,60), 'region':(2880,22,280), 'galaxy':(20160,55,850)}
# Fare multiplier, burn multiplier, time multiplier, encounter probability
LANES = {'standard':(100,100,100,20), 'express':(200,145,50,12), 'smuggler':(40,90,50,40)}
UPGRADES = {'drive':(3,5000), 'shields':(2,5000), 'plating':(2,3000), 'tank':(2,2000)}
INCIDENTS = {
    'Pirates':'Two cutters cross your bow. One has painted a customs stripe over the scorch marks.',
    'Patrol':'A patrol flashes a stop signal. Its transponder repeats your registration.',
    'Debris':'A line of loose cargo pods spins out of the dark, straight through your approach.',
    'Derelict':'A drifting courier blinks a docking request. Its airlock is open to vacuum.',
    'Beacon':'A second beacon answers the first. Each insists the other route is mined.',
    'Customs':'A customs drone matches your course and repeats an inspection order in three languages.',
    'Signal':'A distress call loops from empty space. Its timestamp is eleven years old.',
    'Storm':'An ion storm front folds across the lane, bright as a welding arc.',
    'Traffic':'An ore convoy crosses the lane under escort, running without transponders.',
    'Tug':'A salvage tug claims tow rights over your hull and starts matching velocity.',
    'Quarantine':'A quarantine beacon orders every ship in the lane to hold position for screening.',
    'Echo':'Your own transponder answers from ahead, eleven seconds early.'}
RESPONSES = {
    'evade':('Fly through the gap', 10,4,0,9),
    'detour':('Take the long way around', 90,6,0,0),
    'escort':('Pay for a harbor escort', 20,0,450,0),
    'brace':('Hold course behind the shields', 5,0,0,16),
    'wait':('Go dark and wait for a clear track',180,0,0,0),
    'scan':('Map a passage on passive sensors',45,2,0,3)}

# Batch 3 data lift: incident-specific response rows (fixture shape).
# Selection wiring is game-side: responses() still returns the six generic
# RESPONSES until ChatGPT merges these per pending incident; costs/minutes
# here are engine-stamped results, never narrator inputs.
INCIDENT_RESPONSES = {
    'Pirates': [{'id': 'pay_toll', 'label': 'Pay the painted toll', 'credits': 300, 'minutes': 15}, {'id': 'run_blockade', 'label': 'Run the blockade', 'hull_risk': 'high', 'minutes': 20}],
    'Patrol': [{'id': 'submit_scan', 'label': 'Submit to the scan', 'minutes': 30}, {'id': 'spoof_reply', 'label': 'Answer with the duplicate transponder', 'risk': 'exposure'}],
    'Debris': [{'id': 'thread_field', 'label': 'Thread the pod field', 'minutes': 25}, {'id': 'salvage_pod', 'label': 'Tractor one pod aboard', 'minutes': 40}],
    'Derelict': [{'id': 'dock_suit', 'label': 'Dock in suits, airlock first', 'minutes': 60}, {'id': 'mark_report', 'label': 'Mark and report it', 'minutes': 10}],
    'Beacon': [{'id': 'trust_first', 'label': 'Trust the first beacon', 'risk': 'mines'}, {'id': 'probe_route', 'label': 'Probe with a sensor sweep', 'minutes': 35}],
    'Customs': [{'id': 'open_hold', 'label': 'Open the hold for inspection', 'minutes': 45}, {'id': 'bonded_papers', 'label': 'Present bonded papers', 'credits': 150}],
    'Signal': [{'id': 'answer_old', 'label': 'Answer the eleven-year-old call', 'minutes': 20}, {'id': 'log_silent', 'label': 'Log it and stay silent', 'minutes': 5}],
    'Storm': [{'id': 'ride_front', 'label': 'Ride the ion front', 'hull_risk': 'medium'}, {'id': 'shelter_shadow', 'label': 'Shelter in a planet shadow', 'minutes': 120}],
    'Traffic': [{'id': 'match_convoy', 'label': 'Match convoy speed, no transponder', 'minutes': 30}, {'id': 'hail_escort', 'label': 'Hail the escort', 'risk': 'attention'}],
    'Tug': [{'id': 'contest_claim', 'label': 'Contest tow rights on record', 'minutes': 25}, {'id': 'pay_release', 'label': 'Pay the release fee', 'credits': 400}],
    'Quarantine': [{'id': 'hold_screen', 'label': 'Hold for screening', 'minutes': 90}, {'id': 'medical_papers', 'label': 'Present clinic papers', 'minutes': 20}],
    'Echo': [{'id': 'change_course', 'label': 'Change course off your own echo', 'minutes': 30}, {'id': 'answer_self', 'label': 'Answer yourself, eleven seconds early', 'risk': 'unknown'}],
}
PENDING = 'flight-intercept'


def number(n,lo,hi):
    return type(n) is int and lo <= n <= hi


def seed(r):
    assets = r['inventory'].get('assets',[])
    hull = next((s for s in assets if isinstance(s,str) and
                 s.lower() in ('modified light freighter','light freighter','courier ship','scout ship')),None)
    ship = None if not hull else dict(name=hull, hull=100, fuel=100, drive=4, berth=None,
                                    upgrades={key:0 for key in UPGRADES}, crew={}, pending=None)
    return dict(schema=1,owner=r['character']['id'],ship=ship, log=[], careers={})


def capacity(s):
    return 100+25*s['upgrades']['tank']


def validate(f,r):
    require(isinstance(f,dict) and f.get('schema')==1 and f.get('owner')==r['character']['id']
            and isinstance(f.get('log'),list) and isinstance(f.get('careers'),dict),'Invalid flight ledger')
    s = f['ship']
    pending = r['context_pack'].get('pending_action') == PENDING
    if s is None:
        require(not pending and not f['log'] and not f['careers'],'Unbound ship history')
        return
    require(s['name'] in r['inventory'].get('assets',[]) and number(s['hull'],1,100)
            and set(s['upgrades'])==set(UPGRADES) and
            all(number(v,0,UPGRADES[k][0]) for k,v in s['upgrades'].items()) and
            s['drive']==4-s['upgrades']['drive'] and number(s['fuel'],0,capacity(s)), 'Invalid ship state')
    ids = {n['id'] for n in r['npcs']['records']}
    require(set(s['crew'])<=set(ROLES) and len(set(s['crew'].values()))==len(s['crew'])
            and set(s['crew'].values())<=f['careers'].keys() and f['careers'].keys()<=ids,'Invalid crew')
    for person in f['careers'].values():
        require(number(person['pay'],0,10000) and number(person['loyalty'],0,100)
                and set(person['skills'])==set(ROLES) and all(number(v,0,20) for v in person['skills'].values()),
                'Invalid crew record')
    require(bool(s['pending'])==pending,'Inconsistent flight decision')
    if pending:
        leg = s['pending']
        require(leg['incident'] in INCIDENTS and number(leg['remaining'],1,100000)
                and leg['to'] and r['context_pack']['loc']==leg['position'] and s['berth'] is None,
                'Invalid interrupted voyage')
    receipts=[x['flight'] for x in r['history']['events'] if isinstance(x,dict) and 'flight' in x and
              isinstance(x['flight'],dict) and 'op' in x['flight']]
    require(receipts==f['log'],'Flight history mismatch')
    require(len({x['action'] for x in f['log']})==len(f['log']),'Repeated flight receipt')
    for x in f['log']:
        require(x['minutes']>0 and x['paid']>=0 and x['turn']<=r['clock_state']['turn'],'Invalid flight receipt')


def ship_view(r):
    f = r.get('flight') or seed(r)
    s = f['ship']
    if s is None:
        return None
    crew = []
    people = {n['id']:n for n in r['npcs']['records']}
    for role, cid in sorted(s['crew'].items()):
        actor, career = people[cid], f['careers'][cid]
        crew.append(dict(role=role,name=actor.get('public_name') or 'Crew member',
                         pay=career['pay'],skill=career['skills'][role],loyalty=career['loyalty']))
    return dict(name=s['name'],hull=s['hull'],fuel=s['fuel'],capacity=capacity(s),drive=s['drive'],
                upgrades=s['upgrades'],crew=crew,berth=s['berth'],
                incident=(s['pending'] or {}).get('incident'),destination=(s['pending'] or {}).get('to'))


def skill(f,role):
    cid = f['ship']['crew'].get(role)
    return 0 if not cid else 1+f['careers'][cid]['skills'][role]


def train(f,role):
    cid = f['ship']['crew'].get(role)
    if cid:
        skills = f['careers'][cid]['skills']
        skills[role] = min(20,skills[role]+1)


def local_board(r,s):
    scene = r['context_pack']
    board = scene.get('flight_board') or {}
    require(board.get('ship')==s['name'] and board.get('port')==scene['loc']
            and s['berth'] in (None,scene['loc']) and isinstance(board.get('routes'),dict),
            'No confirmed local berth')
    return board


def quote(r,to,lane):
    f = r['flight']
    s = f['ship']
    require(s and not s['pending'] and lane in LANES,'No available flight')
    board = local_board(r,s)
    band = board['routes'].get(to)
    require(isinstance(to,str) and to.strip() and to!=board['port'] and band in BANDS,'Uncharted route')
    base,burn,tariff = BANDS[band]
    fare,factor,speed,risk = LANES[lane]
    minutes = max(1,(base*s['drive']*speed*(100-skill(f,'navigator'))+29999)//30000)
    fuel = (burn*factor*(100-skill(f,'engineer'))+9999)//10000
    wages = sum(f['careers'][cid]['pay'] for cid in s['crew'].values())
    cost = tariff*fare//100+wages
    return dict(to=to,band=band,lane=lane,minutes=minutes,fuel=fuel,paid=cost,wages=wages,
                risk=max(1,risk-skill(f,'pilot')//2))


def incident(f,plan):
    # The lane changes exposure. Editing narration, action IDs or the preview cannot reroll a route.
    leg = sum(x['op']=='depart' for x in f['log'])
    key = json.dumps([f['owner'],f['ship']['name'],leg,plan['to']],ensure_ascii=False)
    bits = hashlib.sha256(key.encode()).digest()
    if int.from_bytes(bits[:4],'big')%100 >= plan['risk']:
        return None
    roll = int.from_bytes(bits[4:8],'big')%100
    return next(name for edge,name in zip((24,40,50,58,66,72,77,82,87,92,96,100),INCIDENTS) if roll<edge)


def responses(f):
    s = f['ship']
    result = {}
    for code,(label,minutes,fuel,cost,damage) in RESPONSES.items():
        if code=='evade':
            damage -= skill(f,'pilot')
        if code=='scan':
            minutes = max(10,minutes-skill(f,'navigator'))
        damage = max(0,damage-3*s['upgrades']['shields']-2*s['upgrades']['plating'])
        result[code]=dict(label=label,minutes=minutes,fuel=fuel,paid=cost,damage=damage)
    return result


def move_crew(r,s,place):
    for actor in r['npcs']['records']:
        if actor['id'] in s['crew'].values():
            for field in ('location','locationId'):
                if field in actor:
                    actor[field]=place


def arrive(r,f,to):
    s = f['ship']
    s.update(berth=to,pending=None)
    r['context_pack'].update(loc=to,pending_action=None)
    from corellia import local, OFFICES
    if local(to):
        r['context_pack']['faction_offices'] = list(OFFICES)
    move_crew(r,s,to)
    train(f,'navigator')
    for cid in s['crew'].values():
        row = f['careers'][cid]
        row['loyalty']=min(100,row['loyalty']+1)


def apply(r,action,command):
    f = r['flight']
    s,pc,scene = f['ship'],r['character'],r['context_pack']
    require(s and pc['alive'] and not r['gate_run'].get('active') and not r['progression']['combat']
            and scene.get('pending_action') in (None,PENDING), 'Finish the current action first')
    require(isinstance(command,dict),'Invalid flight command')
    kind = command.get('op')
    arguments = {'depart':{'to','lane'}, 'respond':{'choice'}, 'hire':{'npc','role'},
                 'release':{'role'}, 'upgrade':{'part'}, 'repair':set(), 'refuel':set()}
    require(kind in arguments and set(command)==arguments[kind]|{'op'},'Invalid flight fields')
    require((kind=='respond')==bool(s['pending']),'Resolve the current flight decision first')
    people = {n['id']:n for n in r['npcs']['records']}
    if kind!='respond':
        local_board(r,s)
        s['berth']=scene['loc']
    paid,minutes = 0,10
    start_fuel,start_hull = s['fuel'],s['hull']
    change = {}
    if kind=='hire':
        cid,role = command['npc'],command['role']
        n = people.get(cid)
        offer = (n or {}).get('crew_offer') or {}
        require(role in ROLES and role not in s['crew'] and cid not in s['crew'].values()
                and active(n) and n.get('public_name') and n.get('identity_known') is not False
                and (n.get('public_contact') or {}).get('identified') is not False
                and not n.get('private') and not n.get('hidden') and n.get('known') is not False
                and n.get('visibility','public') in ('public','player','observed')
                and n.get('locationId',n.get('location'))==scene['loc']
                and offer.get('accepted') is True and role in offer.get('roles',[])
                and number(offer.get('pay'),0,10000),'Require an identified local recruit with agreed terms')
        row = f['careers'].setdefault(cid,dict(loyalty=50,skills={k:0 for k in ROLES}))
        row['pay']=offer['pay']
        s['crew'][role]=cid
        n.pop('crew_offer')
    elif kind=='release':
        role=command['role']
        require(role in s['crew'],'Empty station')
        s['crew'].pop(role)
    elif kind=='upgrade':
        part=command['part']
        require(part in UPGRADES and s['upgrades'][part]<UPGRADES[part][0],'Upgrade unavailable')
        paid=UPGRADES[part][1]*(s['upgrades'][part]+1)
        s['upgrades'][part]+=1
        if part=='drive':
            s['drive']-=1
        minutes=120
    elif kind=='repair':
        require(s['hull']<100,'Hull already sound')
        paid=(100-s['hull'])*(35-skill(f,'engineer'))
        minutes=30
        s['hull']=100
        train(f,'engineer')
    elif kind=='refuel':
        require(s['fuel']<capacity(s),'Tanks already full')
        paid=8*(capacity(s)-s['fuel'])
        s['fuel']=capacity(s)
        minutes=15
    elif kind=='depart':
        require(s['hull']>=30 and all(active(people[cid]) and f['careers'][cid]['loyalty']>=30
                and people[cid].get('locationId',people[cid].get('location'))==s['berth']
                for cid in s['crew'].values()),'Repair hull or resolve unavailable crew')
        plan=quote(r,command['to'],command['lane'])
        require(s['fuel']>=plan['fuel'],'Insufficient fuel')
        paid,minutes=plan['paid'],plan['minutes']
        if type(clock_limit:=r['clock_state'].get('o66')) is int and clock_limit>0:
            require((minute(r['clock_state'])+minutes+180)//1440 < r['clock_state']['day']+clock_limit,
                    'Route could cross the campaign deadline')
        for cid in s['crew'].values():
            for wallet in accounts(people[cid]):
                wallet['credits']+=f['careers'][cid]['pay']
        s['fuel']-=plan['fuel']
        scene.pop('flight_board')
        scene.pop('faction_offices',None)
        event=incident(f,plan)
        change.update(plan=plan,incident=event)
        if event:
            minutes//=2
            position='In transit · '+plan['to']
            s.update(berth=None,pending=dict(incident=event,to=plan['to'],position=position,
                                           remaining=plan['minutes']-minutes))
            scene.update(pending_action=PENDING,loc=position)
            move_crew(r,s,position)
        else:
            arrive(r,f,plan['to'])
    else:
        choice=command['choice']
        options=responses(f)
        require(choice in options,'Unknown response')
        resolution=options[choice]
        require(s['fuel']>=resolution['fuel'],'Insufficient reserve')
        paid=resolution['paid']
        minutes=s['pending']['remaining']+resolution['minutes']
        s['fuel']-=resolution['fuel']
        s['hull']-=resolution['damage']
        if choice=='evade':
            train(f,'pilot')
        if resolution['damage']>=10:
            for cid in s['crew'].values():
                row=f['careers'][cid]
                row['loyalty']=max(0,row['loyalty']-10)
        change.update(choice=choice,incident=s['pending']['incident'])
        arrive(r,f,s['pending']['to'])
    require(pc['credits']>=paid,'Insufficient credits')
    pc['credits']-=paid
    clock=r['clock_state']
    days,at=divmod(minute(clock)+minutes,1440)
    elapsed=days-clock['day']
    if type(clock.get('o66')) is int and clock['o66']>0:
        require(elapsed<clock['o66'],'Resolve the campaign countdown before crossing its deadline')
        clock['o66']-=elapsed
    clock.update(day=days,local_time=f'{at//60:02d}:{at%60:02d}')
    scene.update({k:clock[k] for k in ('day','local_time','o66') if k in clock})
    entry=dict(action=action,turn=clock['turn'],op=kind,paid=paid,minutes=minutes,
               fuel=s['fuel']-start_fuel,hull=s['hull']-start_hull,**change)
    f['log'].append(entry)
    return entry


def prepare(snapshot,proposal):
    require(set(proposal)=={'expected_revision','action_id','checkpoint','flight','scene'}
            and proposal['checkpoint']==snapshot['sha256'],'Use one checkpoint-bound flight action')
    r=copy.deepcopy(snapshot['records'])
    if 'flight' not in r:
        r['flight']=seed(r)
    scene=r['context_pack']
    narration=proposal['scene']
    require(isinstance(narration,dict) and set(narration)=={'prose','objective','choices'}
            and isinstance(narration['choices'],list) and len(narration['choices'])==6
            and all(isinstance(v,str) and v.strip() for v in [narration['prose'],narration['objective'],*narration['choices']])
            and len({c.strip().casefold() for c in narration['choices']})==6,'Supply six distinct next actions')
    action=proposal['action_id']
    clock=r['clock_state']
    clock['turn']+=1
    scene['turn']=clock['turn']
    receipt=apply(r,action,proposal['flight'])
    scene.pop('action_rules',None)
    scene.pop('action_requirements',None)
    scene.update(copy.deepcopy(narration),prose_turn=clock['turn'])
    if scene.get('pending_action')==PENDING:
        problem=r['flight']['ship']['pending']['incident']
        scene.update(prose=INCIDENTS[problem],objective='Resolve the interception',
                     choices=[x['label'] for x in responses(r['flight']).values()])
    r['history']['events'].append(dict(action_id=action,turn=clock['turn'],day=clock['day'],
                                     time=clock['local_time'],event=scene['prose'],flight=receipt))
    return r


def inspect(r):
    result=dict(ship=ship_view(r),routes=[])
    if not result['ship']:
        return result
    f=r['flight']
    s=f['ship']
    if s['pending']:
        result['responses']=responses(f)
    elif r['context_pack'].get('flight_board'):
        for to in local_board(r,s)['routes']:
            for lane in LANES:
                result['routes'].append(quote(r,to,lane))
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--save',type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(inspect(load(args.save)['records']),indent=2))

