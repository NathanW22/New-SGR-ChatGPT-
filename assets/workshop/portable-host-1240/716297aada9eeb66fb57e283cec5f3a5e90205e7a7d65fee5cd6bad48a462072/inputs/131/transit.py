"""File campaign mobility. One private itinerary per actor, one clock and no implicit edges."""
import heapq
import re

from campaign_save import digest, require
from journeys import eligible
from world_sim import minute, schedule

# A passage represents already established access. No tickets or money are minted.
# Base minutes, chance of a hold, additional minutes. Provisional tuning.
MODES = {'walk': (30, 0, 0), 'tram': (15, 20, 5), 'shuttle': (180, 20, 30)}
PURPOSES = {'appointment', 'work', 'return'}
DUTIES = {'patrol', 'investigation', 'free', 'off duty'}
ACTIVE = {'moving', 'waiting'}


def place(n):
    return n.get('locationId') or n.get('location')


def valid_id(value):
    return isinstance(value, str) and bool(re.fullmatch('[a-z][a-z0-9_-]{0,47}', value))


def valid_place(value):
    return isinstance(value, str) and 0 < len(value) <= 160 and value.strip() == value


def check_edge(edge, people):
    require(isinstance(edge, dict) and set(edge)=={'id','origin','to','mode','riders','open'}
            and valid_id(edge['id']) and valid_place(edge['origin']) and valid_place(edge['to'])
            and edge['origin']!=edge['to'] and isinstance(edge['mode'],str) and edge['mode'] in MODES
            and type(edge['open']) is bool and isinstance(edge['riders'],list) and edge['riders']
            and all(isinstance(x,str) and x in people for x in edge['riders'])
            and len(set(edge['riders']))==len(edge['riders']), 'Invalid directed passage')


def register(r, updates, action):
    """Register access and commitments at the end of this turn, never retroactively."""
    w=r['world_sim']
    if not updates:
        return set()
    require(isinstance(updates,dict) and set(updates)<={'passages','trips','cancel'}
            and all(isinstance(v,list) for v in updates.values()), 'Invalid transit changes')
    state=w.setdefault('transit',dict(routes={},plans={},legs={},version=1))
    people={n['id']:n for n in r['npcs']['records']}
    changed=set()
    for edge in updates.get('passages',[]):
        check_edge(edge, people)
        key=edge['id']
        saved=state['routes'].get(key)
        require(key not in changed and (not saved or dict(saved,open=edge['open'])==edge),
                'Passage identity changed')
        if saved!=edge:
            state['routes'][key]=edge
            changed.add(key)
    busy={p['actor'] for p in state['plans'].values() if p['state'] in ACTIVE}
    for key in updates.get('cancel',[]):
        plan=state['plans'].get(key) if valid_id(key) else None
        require(plan and plan['state'] in ACTIVE, 'No active itinerary')
        plan.update(state='cancelled',ended=w['cursor'])
        state['legs'].pop(plan['actor'],None)
    for plan in updates.get('trips',[]):
        require(isinstance(plan,dict) and set(plan)=={'id','actor','to','purpose'}
                and valid_id(plan['id']) and plan['id'] not in state['plans']
                and isinstance(plan['purpose'],str) and plan['purpose'] in PURPOSES
                and isinstance(plan['actor'],str) and plan['actor'] in people
                and valid_place(plan['to']), 'Invalid travel commitment')
        who=plan['actor']
        n=people[who]
        require(eligible(n) and valid_place(place(n)) and place(n)!=plan['to']
                and who not in busy and who not in state['legs'], 'Actor cannot start another itinerary')
        busy.add(who)
        state['plans'][plan['id']]=dict(plan,action=action,since=w['cursor'],state='waiting')
    return changed


def intervals(before, after, start, end):
    """Intersect both duty sheets. Adjacent intervals remain distinct shift boundaries."""
    if start>=end:
        return
    pairs=[(max(a,c),min(b,d)) for a,b,x in schedule(before) if x.casefold() in DUTIES
           for c,d,y in schedule(after) if y.casefold() in DUTIES and max(a,c)<min(b,d)]
    if not pairs:
        return
    for day in range(start//1440,(end-1)//1440+1):
        for a,b in pairs:
            left=max(start,day*1440+a)
            boundary=day*1440+b
            if left<min(end,boundary):
                yield left,min(end,boundary),boundary


def graph(routes, changed=()):
    result={}
    for key,edge in routes.items():
        if edge['open'] and key not in changed:
            for who in edge['riders']:
                result.setdefault((who,edge['origin']),[]).append(edge)
    return result


def path(network, who, origin, target):
    """Minimum published travel time, stable ID tie break, no foresight about delays."""
    todo=[(0,(),origin)]
    seen=set()
    while todo:
        cost,ids,node=heapq.heappop(todo)
        if node in seen:
            continue
        if node==target:
            return ids
        seen.add(node)
        for edge in network.get((who,node),()):
            heapq.heappush(todo,(cost+MODES[edge['mode']][0],ids+(edge['id'],),edge['to']))
    return ()


def reserve(old, current):
    """Keep an active rider out of simultaneous job, practice and crew settlement."""
    w=old.get('world_sim',{})
    t=w.get('transit')
    if not t:
        return set()
    people={n['id']:n for n in current['npcs']['records']}
    past={n['id']:n for n in old['npcs']['records']}
    busy=set(t['legs'])
    for who in busy:
        require(who in people and place(people[who])==place(past[who]),
                'Travel position belongs to the engine')
    starts={k:p['place'] for k,p in w.get('pursuits',{}).items() if p['state'] in ('waiting','searching')}
    starts.update({p['actor']:p['to'] for p in t['plans'].values() if p['state'] in ACTIVE})
    network=graph(t['routes'])
    for who,target in starts.items():
        n=people.get(who)
        if who in busy or not n or who not in past or not eligible(n):
            continue
        if (place(n) and place(n)!=target and path(network,who,place(n),target)
                and next(intervals(past[who],n,w['cursor'],minute(current['clock_state'])),None)):
            busy.add(who)
    return busy


def price(bank, measures, who, purpose, edge):
    mode=edge['mode']
    base,risk,hold=MODES[mode]
    roll=int(digest([who,purpose,edge['id']])[:8],16)%100
    delay=hold if roll<risk else 0
    quote=bank.quote(bank.build('rider','npc'), [], 'deadline|familiar','pursue',
                     'minutes',base,measures=measures)
    return dict(base=base,delay=delay,minutes=quote['proposed']+delay,
                rules=[x['id'] for x in quote['sources']],bank=quote['pin'])


class Travel:
    def __init__(self,r,old,action,occupied,updates):
        self.world=r['world_sim']
        self.old=old
        self.now=self.world['cursor']
        self.start=minute(old['clock_state']) if old['clock_state'].get('local_time') else self.now
        self.action=action
        self.current={n['id']:n for n in r['npcs']['records']}
        self.past={n['id']:n for n in old['npcs']['records']}
        self.occupied=occupied
        self.bank=None
        self.personal=set()
        self.used=set()
        from encounters import cast
        self.here=cast(r)
        prior=old.get('world_sim',{}).get('transit',{})
        self.changed=register(r,updates,action)
        state=self.world.get('transit',{})
        self.routes=state.get('routes',{})
        self.network=graph(self.routes,self.changed)
        self.legs=state.get('legs',{})
        for who in prior.get('legs',{}):
            require(who not in self.here and who not in occupied, 'Rider is between stops')
        for key,p in state.get('plans',{}).items():
            if p['state'] not in ACTIVE:
                continue
            who=p['actor']
            self.personal.add(who)
            if not eligible(self.current.get(who)):
                p.update(state='cancelled',ended=self.now)
            elif key in prior.get('plans',{}):
                at=self.move(who,p['to'],key,self.now)
                if at is not None:
                    p.update(state='arrived',ended=at)
                else:
                    p['state']='moving' if who in self.legs else 'waiting'

    def move(self,who,target,purpose,until):
        """Return earliest usable arrival. A rider is always tied to a confirmed stop."""
        n=self.current[who]
        old=self.past.get(who)
        origin=place(n)
        if not old or not eligible(old) or not origin or origin!=place(old):
            return None
        if origin==target:
            return self.start
        if who in self.occupied or who in self.here:
            return None
        leg=self.legs.get(who)
        if leg and leg['purpose']!=purpose:
            return None
        if leg:
            self.used.add(who)
            if leg['edge'] in self.changed or not self.routes[leg['edge']]['open']:
                return None
        keys=path(self.network,who,self.routes[leg['edge']]['to'] if leg else origin,target)
        if not keys and not leg:
            return None
        route=iter(((leg['edge'],) if leg else ())+keys)
        key=next(route)
        for left,right,_ in intervals(old,n,self.start,min(until,self.now)):
            while left<right:
                edge=self.routes[key]
                if not leg:
                    if self.bank is None:
                        from trait_lab import read
                        self.bank=read()
                    measures=self.bank.evidence(self.old,who)
                    leg=dict(edge=key,purpose=purpose,depart=left,spent=0,
                             **price(self.bank,measures,who,purpose,edge))
                    leg['pin']=digest(leg)
                    self.legs[who]=leg
                    self.used.add(who)
                spent=min(right-left,leg['minutes']-leg['spent'])
                left+=spent
                leg['spent']+=spent
                if leg['spent']<leg['minutes']:
                    break
                n['locationId']=edge['to']
                self.world['events'].append(dict(kind='arrival',npc=who,minute=left,
                                                  action=self.action,leg=leg))
                del self.legs[who]
                leg=None
                if place(n)==target:
                    return left
                key=next(route,None)
                if key is None:
                    return None
        return None

    def finish(self):
        # A withdrawn report or a changed purpose cannot leave phantom passengers.
        for who in set(self.legs)-self.used:
            del self.legs[who]


def validate(r):
    w=r['world_sim']
    if 'transit' not in w:
        return
    t=w['transit']
    people={n['id']:n for n in r['npcs']['records']}
    require(isinstance(t,dict) and set(t)=={'routes','plans','legs','version'}
            and type(t['version']) is int and t['version']==1
            and all(isinstance(t[k],dict) for k in ('routes','plans','legs')), 'Invalid transit ledger')
    for k,edge in t['routes'].items():
        check_edge(edge,people)
        require(edge['id']==k,'Incorrect passage key')
    active={}
    for k,p in t['plans'].items():
        require(valid_id(k) and p['id']==k and p['actor'] in people and p['purpose'] in PURPOSES
                and valid_place(p['to']) and p['state'] in ACTIVE|{'cancelled','arrived'}
                and type(p['since']) is int and 0<=p['since']<=w['cursor']
                and (p['state'] in ACTIVE and 'ended' not in p or p['state'] not in ACTIVE
                     and type(p['ended']) is int and p['since']<=p['ended']<=w['cursor']),
                'Invalid saved itinerary')
        if p['state'] in ACTIVE:
            require(p['actor'] not in active, 'Conflicting travel commitments')
            active[p['actor']]=p
    for who,leg in t['legs'].items():
        require(isinstance(leg,dict) and who in people and leg.get('edge') in t['routes'],
                'Unknown travel participant or passage')
        plan=active.get(who)
        lead=w.get('pursuits',{}).get(who,{})
        require((plan and plan['state']=='moving' and plan['id']==leg['purpose'])
                or (not plan and lead.get('state') in ('waiting','searching')
                    and lead.get('id')==leg['purpose']), 'Travel has no current purpose')
        require(place(people[who])==t['routes'][leg['edge']]['origin'], 'Unconfirmed travel origin')
    for who,p in active.items():
        require((who in t['legs'])==(p['state']=='moving'), 'Travel progress missing')
    def check(who,leg,at,complete):
        edge=t['routes'].get(leg['edge'])
        require(edge and who in edge['riders'] and type(at) is int
                and isinstance(leg['rules'],list) and len(leg['rules'])<=2
                and all(re.fullmatch(r'EF[0-9]{4}',v) for v in leg['rules'])
                and isinstance(leg['bank'],str) and re.fullmatch(r'[a-f0-9]{64}',leg['bank'])
                and all(type(leg[k]) is int for k in ('base','delay','minutes','spent','depart'))
                and leg['base']>0 and 0<=leg['depart']<=at<=w['cursor']
                and 0<leg['spent']<=leg['minutes']<=leg['base']+leg['delay']
                and (leg['spent']==leg['minutes'])==complete
                and leg['spent']<=at-leg['depart'] and leg['delay']>=0
                and (leg['minutes']-leg['delay'])*4>=leg['base']*3
                and digest(dict({k:v for k,v in leg.items() if k!='pin'},spent=0))==leg['pin'],
                'Invalid transit receipt')
    for who,leg in t['legs'].items():
        check(who,leg,w['cursor'],False)
    arrivals={}
    for e in w['events']:
        if e['kind']=='arrival':
            who=e['npc']
            check(who,e['leg'],e['minute'],True)
            require(e['leg']['depart']>=arrivals.get(who,0), 'Overlapping travel receipts')
            arrivals[who]=e['minute']
    for who,leg in t['legs'].items():
        require(leg['depart']>=arrivals.get(who,0), 'Overlapping travel receipts')

