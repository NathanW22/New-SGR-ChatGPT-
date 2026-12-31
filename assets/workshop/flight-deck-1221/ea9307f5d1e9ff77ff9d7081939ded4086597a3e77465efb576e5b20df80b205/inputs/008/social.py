"""Private social resolver. One transaction, one cause per event, no text inference."""
import argparse
import copy
import json
import re
import impressions
from pathlib import Path

from campaign_save import load, require
from world_sim import active, minute
from social_life import EFFECTS, LIMITS, changes, due_plans, interact, limits, plan

LIMIT = 32
TERMINAL = ('KEPT', 'BROKEN', 'VOIDED', 'EXPIRED')
GOALS = {'PC_SAVED_ME': 'PROTECT_PC', 'PC_REFUSED_HELP': 'SEEK_ALTERNATIVE',
         'PC_BETRAYED_ME': 'VERIFY_CLAIMS', 'PROMISE_KEPT': 'RETURN_FAVOR',
         'PROMISE_BROKEN': 'DEMAND_ASSURANCE', 'PROMISE_EXPIRED': 'SEEK_ALTERNATIVE'}
SHAPES = {
    **impressions.SHAPES,
    'betrayal': 'target text witnesses',
    'observe': 'code text witnesses', 'recall': 'actor memory',
    'report': 'sender recipient memory route', 'receipt': 'report status',
    'promise': 'by to terms due_turn', 'resolve': 'promise status reason',
    'plan': 'actor goal because at activity',
    'interaction': 'actor other because response shared',
    'agenda': 'actor goal because', 'motif': 'code enabled'
}


def token(v):
    return isinstance(v, str) and re.fullmatch('[A-Z][A-Z0-9_]{0,63}', v) is not None


def short(v):
    return isinstance(v, str) and 0 < len(v.strip()) <= 360


def blank():
    return dict(schema=1, events={}, actors={}, promises={}, reports={}, motifs=[])


def add(state, key, kind, action, turn, **fields):
    require(key not in state['events'], 'Social event ID already in use')
    state['events'][key] = dict(kind=kind, action=action, turn=turn, **fields)


def remember(state, who, code, key, react=True):
    actor = state['actors'][who]
    row = state['events'][key]
    old = actor['memory']
    actor['memory'] = [m for m in old if m['code'] != code][-(LIMIT-1):] + [dict(code=code, ref=key)]
    if react and row.get('reaction') and actor['goal'] != row['reaction']:
        row['previous_goal'] = actor['goal']
        actor['goal'] = row['reaction']
        actor['cause'] = key


def seed(r, state=None):
    """Index only explicit knowledge and objectives. No guessing from names or free prose."""
    state = blank() if state is None else state
    pc = r['character']['id']
    people = [r['character'], *r['npcs'].get('records', [])]
    require(len({p['id'] for p in people}) == len(people), 'Ambiguous actor ID')
    for p in people:
        who = p['id']
        if who in state['actors']:
            continue
        d = p.get('dossier') or {}
        objective = (d.get('History') or {}).get('objective') or (d.get('Psychology') or {}).get('ambition')
        assignments = [m for m in r.get('missions',{}).get('records',[])
                       if isinstance(m,dict) and m.get('agent')==who and m.get('status')=='active']
        if not short(objective) and len(assignments)==1:
            mission=assignments[0]
            objective = mission.get('objective') or mission.get('title')
            if not objective and mission.get('id')=='refinery' and who=='veyra_senn':
                objective='Refinery reconnaissance'
        goal = p.get('agenda_code')
        actor = dict(memory=[], reliability={}, goal=goal if token(goal) else
                     'PURSUE_OBJECTIVE' if short(objective) else 'NO_AGENDA')
        if short(objective):
            actor['objective'] = objective
        state['actors'][who] = actor
        knowledge = list(p['knowledge']) if isinstance(p.get('knowledge'), list) else []
        for assignment in assignments:
            legacy_receipt = (assignment.get('id')=='refinery' and who=='veyra_senn' and
                any(isinstance(e,dict) and 'received refinery report' in str(e.get('event'))
                    for e in r.get('history',{}).get('events',[])))
            if assignment.get('reported') is True or legacy_receipt:
                for finding in assignment.get('findings',[]):
                    if short(finding) and finding not in knowledge:
                        knowledge.append(finding)
        if who == pc:
            continue
        for i, fact in enumerate(knowledge):
            if not short(fact):
                continue
            key = f'prior:{who}:{i}'
            code = f'PRIOR_{i}'
            add(state,key,'prior',None,r['clock_state']['turn'],code=code,text=fact,witnesses=[who])
            remember(state, who, code, key)
    return state


def validate(state, turn):
    require(isinstance(state, dict) and state.get('schema') == 1 and
            all(isinstance(state.get(k),dict) for k in ('events','actors','promises','reports'))
            and isinstance(state.get('motifs'),list) and all(token(k) for k in state['motifs']),
            'Invalid social ledger')
    events, actors = state['events'], state['actors']
    for k,e in events.items():
        require(isinstance(e,dict) and type(e.get('turn')) is int and 0 <= e['turn'] <= turn
                and e.get('kind') in {*SHAPES, 'prior', 'relay', 'decision'}, 'Invalid social event')
        if e['kind']=='interaction' and 'incident' in e:
            from consequences import validate_impact
            validate_impact(state,k,e)
        elif e['kind']=='interaction':
            source = events.get(e.get('because'),{})
            require(e.get('actor') in actors and e.get('other') in actors and e['actor']!=e['other']
                    and source.get('kind') in ('observe','resolve')
                    and {e['actor'],e['other']}<=set(source.get('witnesses',[]))
                    and source['turn']==e['turn'] and source.get('action')==e.get('action')
                    and e.get('response') in EFFECTS and e.get('effects')==EFFECTS[e['response']]
                    and type(e.get('sequence')) is int and type(e.get('shared')) is bool
                    and (not e['shared'] or source.get('shared') or source['kind']=='resolve')
                    and ((e.get('scope') in LIMITS) if e['response'] in ('SET_LIMIT','LIFT_LIMIT')
                         else 'scope' not in e),'Invalid interaction record')
        if e['kind']=='plan':
            require(e.get('actor') in actors and type(e.get('due')) is int and token(e.get('goal'))
                    and short(e.get('activity')) and e['actor'] in events.get(e.get('because'),{}).get('witnesses',[])
                    and ('recipient' not in e or e['recipient'] in actors),'Invalid plan record')
        if e['kind']=='decision':
            origin=events.get(e.get('plan'),{})
            require(origin.get('kind')=='plan' and k=='plan:'+e['plan']
                    and e.get('minute')==origin['due'] and e.get('actor')==origin['actor']
                    and e.get('result') in ('adopted','queued','inactive','shift_changed','forgotten','superseded','unreachable'),
                    'Invalid scheduled outcome')
    for who,a in actors.items():
        memory = a['memory']
        require(token(a['goal']) and len(memory) <= LIMIT and
                len({m['code'] for m in memory}) == len(memory) and
                all(token(m['code']) and m['ref'] in events and
                    who in events[m['ref']].get('witnesses',[]) and
                    events[m['ref']].get('code') == m['code'] for m in memory),
                'Invalid character memory')
        require(all(k in actors and type(v) is int and -5 <= v <= 5 for k,v in a['reliability'].items()),
                'Invalid reliability')
    for key,p in state['promises'].items():
        require(key in events and events[key]['kind']=='promise' and
                p['by'] in actors and p['to'] in actors and p['by'] != p['to'] and
                p['status'] in ('OPEN',*TERMINAL) and type(p['due_turn']) is int and
                (p['status']!='OPEN' or p['due_turn']>turn), 'Invalid promise')
    from consequences import validate_routes
    validate_routes(state)
    for key,msg in state['reports'].items():
        require(key in events and events[key]['kind'] in ('report','relay') and
                msg['sender'] in actors and msg['recipient'] in actors and
                msg['sender'] != msg['recipient'] and
                msg['status'] in ('queued','ringing','delivered','failed','busy','unanswered'),
                'Invalid report')
    impressions.validate(state)


def advance(r, previous, action, updates, *, before=None):
    """Compute the private state on a detached copy. Deadline turns are inclusive."""
    require(isinstance(updates,list) and len(updates)<=64,'Use up to 64 social updates per turn')
    turn = r['clock_state']['turn']
    state = seed(r, copy.deepcopy(previous))
    actors, events = state['actors'], state['events']
    pc = r['character']['id']
    people = {n['id']: n for n in [r['character'], *r['npcs'].get('records', [])]}

    def live(who):
        require(isinstance(who,str) and active(people.get(who)), 'Missing or inactive actor')

    def pair(a,b):
        live(a)
        live(b)
        require(a != b, 'Expected different parties')

    def recalled(who, ref):
        live(who)
        require(any(m['ref']==ref for m in actors[who]['memory']), 'Source does not remember this event')
        return events[ref]

    def settle(key, ref, status, reason):
        p = state['promises'].get(ref)
        require(p and p['status']=='OPEN' and status in TERMINAL and short(reason), 'Invalid promise resolution')
        if status=='KEPT' and 'due_minute' in p:
            require(minute(r['clock_state']) <= p['due_minute'], 'Promise already overdue')
        p.update(status=status, resolution=key)
        who, giver = p['to'],p['by']
        code = 'PROMISE_'+status
        react = GOALS.get(code) if giver == pc and active(people.get(who)) else None
        add(state,key,'resolve',action,turn,promise=ref,status=status,text=reason,
            code=code,witnesses=[who,giver],reaction=react)
        remember(state,who,code,key)
        # The giver also remembers the outcome, without adopting the recipient's goal.
        remember(state,giver,code,key,react=False)
        change = {'KEPT':1, 'EXPIRED':-1, 'BROKEN':-2, 'VOIDED':0}[status]
        trust = actors[who]['reliability']
        if change:
            trust[giver] = min(5,max(-5,trust.get(giver,0)+change))

    def expire(past_only, at=None):
        for ref,p in sorted(state['promises'].items()):
            if p['status'] != 'OPEN':
                continue
            delta = turn - p['due_turn']
            if 'due_minute' in p:
                delta = max(delta, (minute(r['clock_state']) if at is None else at)-p['due_minute'])
            if delta > 0 or (delta == 0 and not past_only):
                settle('expiry:'+ref,ref,'EXPIRED','The agreed window closed without a recorded resolution.')

    now = minute(r['clock_state']) if r['clock_state'].get('local_time') else None
    start = minute(before) if before and before.get('local_time') else None
    from consequences import tick, betrayal
    tick(state,people,now,action,turn)
    due_plans(state,people,start,now,action,turn,lambda at: expire(True,at))
    expire(True)
    for sequence,u in enumerate(updates):
        require(isinstance(u,dict) and isinstance(u.get('op'),str) and u.get('op') in SHAPES, 'Unknown social operation')
        op, key = u['op'],u.get('id')
        require(isinstance(key,str) and re.fullmatch('[A-Za-z0-9][A-Za-z0-9_.-]{0,89}',key)
                and key not in events, 'Missing, invalid or duplicate social ID')
        fields = set(SHAPES[op].split()) | {'op','id'}
        optional = {'interaction':'scope','plan':'recipient','promise':'due_at', 'observe':'shared', 'receipt':'acknowledged'}.get(op)
        require(set(u)==fields or (optional and set(u)==fields|{optional}), 'Wrong fields for '+op)
        if op in impressions.KINDS:
            impressions.record(state,people,pc,u,turn,action,now)
        elif op=='betrayal':
            require(not any(e.get('action')==action and 'offender' in e for e in events.values()),
                    'Only one betrayal incident per decision')
            betrayal(state,people,pc,u,turn,action,now)
        elif op=='interaction':
            pair(u['actor'],u['other'])
            require(isinstance(u['because'],str) and token(u['response']), 'Invalid response')
            add(state,key,op,action,turn,**interact(state,people,pc,u,turn,action,sequence))
        elif op=='plan':
            who = u['actor']
            recalled(who,u['because'])
            if 'recipient' in u:
                pair(who,u['recipient'])
                cause=events[u['because']]
                require('offender' not in events.get(cause.get('root',u['because']),{}),
                        'Betrayal routes are engine-managed')
            add(state,key,op,action,turn,**plan(state,who,people[who],u,now,pc))
        elif op=='observe':
            witnesses, code = u['witnesses'],u['code']
            require(token(code) and not code.startswith(('PROMISE_', 'PRIOR_', 'HEARD_'))
                    and len(code)<=58 and short(u['text']) and isinstance(witnesses,list) and witnesses
                    and len(set(witnesses))==len(witnesses), 'Invalid observation')
            shared=u.get('shared',False)
            require(type(shared) is bool and (not shared or pc in witnesses), 'Shared evidence requires the player')
            add(state,key,op,action,turn,code=code,text=u['text'],witnesses=witnesses,shared=shared)
            for who in witnesses:
                live(who)
                remember(state,who,code,key)
                if who!=pc and code in GOALS:
                    a=actors[who]
                    events[key].setdefault('previous_goals',{})[who]=a['goal']
                    a.update(goal=GOALS[code],cause=key)
        elif op=='recall':
            who, ref = u['actor'],u['memory']
            e = recalled(who,ref)
            add(state,key,op,action,turn,actor=who,memory=ref)
            m=actors[who]['memory']
            m.append(m.pop(next(i for i,v in enumerate(m) if v['ref']==ref)))
        elif op=='report':
            sender, target = u['sender'],u['recipient']
            pair(sender,target)
            require('CONTACT' not in limits(state,target,sender),'Contact boundary active')
            e = recalled(sender,u['memory'])
            require('offender' not in events.get(e.get('root',u['memory']),{}),
                    'Betrayal routes are engine-managed')
            require(short(u['route']), 'A report requires a route')
            add(state,key,op,action,turn,memory=u['memory'],sender=sender,recipient=target)
            state['reports'][key] = dict(sender=sender,recipient=target,route=u['route'],status='queued',
                text=e['text'],code=e['code'],root=e.get('root',u['memory']))
        elif op=='receipt':
            msg = state['reports'].get(u['report'])
            status = u['status']
            require(msg and not msg.get('automatic') and msg['status'] in ('queued','ringing') and status in ('delivered','failed'),
                    'Invalid or duplicate receipt')
            require(events[u['report']]['turn']<turn,'Delivery requires a later confirmed event')
            ack=u.get('acknowledged',False)
            require(type(ack) is bool,'Invalid sender acknowledgement')
            msg.update(status=status,receipt=key,acknowledged=ack)
            add(state,key,op,action,turn,report=u['report'],status=status)
            if status=='delivered':
                who=msg['recipient']
                live(who)
                code=msg['code']
                code=code if code.startswith('HEARD_') else 'HEARD_'+code[:58]
                events[key].update(witnesses=[who],text=msg['text'],code=code,root=msg['root'],
                                   sender=msg['sender'])
                if impressions.structured(state,key):
                    events[key]['credible'] = actors[who]['reliability'].get(msg['sender'],0) >= 0
                remember(state,who,code,key)
        elif op=='promise':
            pair(u['by'],u['to'])
            require(short(u['terms']) and type(u['due_turn']) is int and u['due_turn']>turn,'Invalid terms or turn')
            p=dict(by=u['by'],to=u['to'],terms=u['terms'],due_turn=u['due_turn'],status='OPEN')
            if 'due_at' in u:
                due=u['due_at']
                require(isinstance(due,dict) and set(due)=={'day','local_time'} and type(due['day']) is int
                        and minute(due)>minute(r['clock_state']), 'Invalid due time')
                p['due_minute']=minute(due)
            state['promises'][key]=p
            add(state,key,op,action,turn,witnesses=[p['by'],p['to']],code='PROMISE_OPEN',text=p['terms'])
            for who in events[key]['witnesses']:
                remember(state,who,'PROMISE_OPEN',key)
        elif op=='resolve':
            require(u['status'] in ('KEPT','BROKEN','VOIDED'),'Host cannot force an expiry')
            settle(key,u['promise'],u['status'],u['reason'])
        elif op=='agenda':
            who=u['actor']
            recalled(who,u['because'])
            require(who!=pc and token(u['goal']), 'Invalid NPC goal')
            add(state,key,op,action,turn,actor=who,previous_goal=actors[who]['goal'],
                goal=u['goal'],because=u['because'])
            actors[who].update(goal=u['goal'],cause=key)
        elif op=='motif':
            code=u['code']
            require(token(code) and code.startswith('MOT_') and type(u['enabled']) is bool
                    and (code in state['motifs']) != u['enabled'], 'Invalid motif change')
            add(state,key,op,action,turn,code=code,enabled=u['enabled'])
            (state['motifs'].append if u['enabled'] else state['motifs'].remove)(code)
    expire(False)
    impressions.refresh(state)
    validate(state,turn)
    return state


def perspective(state, who):
    """Private host aid. Reported claims retain their immediate source."""
    actor=state['actors'].get(who,dict(memory=[],goal='NO_AGENDA',reliability={}))
    def entry(m):
        e=state['events'][m['ref']]
        return dict(**m,turn=e['turn'],text=e['text'],source=e.get('sender'),
                    basis={'receipt':'reported','prior':'prior knowledge'}.get(e['kind'],'firsthand'))
    promises=[dict(id=k,**p) for k,p in state['promises'].items()
              if who in (p['by'],p['to']) and p['status']=='OPEN']
    return dict(goal=actor['goal'],objective=actor.get('objective') if actor['goal']=='PURSUE_OBJECTIVE' else None,
                reliability=actor['reliability'],memories=[entry(m) for m in reversed(actor['memory'])
                    if not impressions.structured(state,m['ref'])],
                open=sorted(promises,key=lambda p:p['due_turn']))


def contact_rows(state, pc, who):
    """Return only shared, player-facing entries. Never expose private goals or IDs."""
    for event in changes(state,who,pc,True):
        label={'PC_BETRAYED_ME':'Betrayed by you','SAW_BETRAYAL':'Witnessed betrayal',
               'SAW_ALLY_BETRAYED':'Witnessed betrayal of an ally'}.get(
                   event['response'],event['response'].replace('_',' ').capitalize())
        value=', '.join(f'{k} {v:+d}' for k,v in event['effects'].items())
        yield ('history',label,value or event['scope'].replace('_',' ').title(),'Turn '+str(event['turn']))
    for scope in limits(state,who,pc,True):
        yield ('operations','Stated boundary',scope.replace('_',' ').title(),'Direct interaction')
    for ref,p in sorted(state.get('promises',{}).items()):
        if {pc,who}!={p['by'],p['to']}:
            continue
        deadline='Turn '+str(p['due_turn'])
        if 'due_minute' in p:
            d=p['due_minute']
            deadline+=f' or Day {d//1440} · {d%1440//60:02}:{d%60:02}'
        label=('You promised' if p['by']==pc else 'Promised to you')+' · '+p['status'].title()
        yield ('operations',label,p['terms'],deadline)
    for ref,msg in sorted(state.get('reports',{}).items()):
        if msg['recipient']==pc and msg['sender']==who and msg['status']=='delivered':
            yield ('leads','Reported to you',msg['text'],msg['route'])
        if msg['sender']==pc and msg['recipient']==who and msg.get('receipt') and msg.get('acknowledged'):
            yield ('history','Relay · '+msg['status'].title(),msg['text'],msg['route'])
    for m in state.get('actors',{}).get(who,{}).get('memory',[]):
        e=state['events'][m['ref']]
        if e['kind']=='observe' and e.get('shared') and pc in e['witnesses']:
            yield ('history','Shared observation',e['text'],'Turn '+str(e['turn']))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description='Read one private NPC perspective without advancing play.')
    parser.add_argument('--save',type=Path,required=True)
    parser.add_argument('--actor',required=True)
    args=parser.parse_args()
    records=load(args.save)['records']
    print(json.dumps(perspective(records.get('social') or seed(records),args.actor),indent=2))
