"""Actor decisions derived solely from saved shifts, memories and personal ties."""
from campaign_save import require
from world_sim import active, minute, schedule

# Each reaction is one actor's response to one event. Never mirror a feeling.
EFFECTS = {
    'BACKED_UP': {'trust': 4, 'loyalty': 3},
    'CONFIDENCE_BROKEN': {'trust': -8, 'loyalty': -4},
    'FAIR_DEAL': {'respect': 3, 'trust': 2},
    'OUTMANEUVERED': {'rivalry': 5, 'respect': 1},
    'TRUCE': {'rivalry': -6, 'trust': 1},
    'SHOWED_INTEREST': {'attraction': 3},
    'LOST_INTEREST': {'attraction': -4},
    'SET_LIMIT': {}, 'LIFT_LIMIT': {},
}
LIMITS = {'CONTACT', 'PERSONAL_QUESTIONS', 'FLIRTING', 'VISITS'}


def shift(npc, when):
    """Return half-open duty intervals, including the next day after midnight."""
    if when is None:
        return {}
    today = when - when % 1440
    slots = schedule(npc)
    result = {}
    for day in (today, today + 1440):
        for start, end, task in slots:
            if day+start <= when < day+end:
                result.update(activity=task, until=day+end)
            elif day+start > when:
                result.update(nextActivity=task, nextAt=day+start)
                return result
    return result


def changes(state, who, other, public=False):
    rows = [e for e in state.get('events',{}).values()
            if e.get('kind') == 'interaction' and e['actor'] == who and e['other'] == other
            and (not public or e['shared'])]
    return sorted(rows, key=lambda e: (e['turn'],e['sequence']))


def limits(state, who, other, public=False):
    blocked = set()
    for row in changes(state,who,other,public):
        if row['response']=='SET_LIMIT':
            blocked.add(row['scope'])
        elif row['response']=='LIFT_LIMIT':
            blocked.discard(row['scope'])
    return sorted(blocked)


def scores(state, who, other, base, public=False):
    out = dict(base)
    for row in changes(state,who,other,public):
        for k,amount in row['effects'].items():
            if k in out:
                out[k] = max(0,min(100,out[k]+amount))
    return out


def interact(state, people, pc, op, turn, action, sequence):
    actor, other, source = op['actor'], op['other'], op['because']
    cause = state['events'].get(source)
    response = op['response']
    require(actor!=pc and active(people.get(actor)) and active(people.get(other)) and actor!=other,
            'Use a living NPC and a distinct participant')
    require(cause and cause['kind'] in ('observe','resolve') and cause.get('status')!='EXPIRED'
            and cause['turn']==turn
            and cause['action']==action and {actor,other} <= set(cause['witnesses']),
            'A reaction requires a direct interaction recorded in this turn')
    require('offender' not in cause,'Betrayal reactions are engine-managed')
    require(response in EFFECTS and type(op['shared']) is bool, 'Unknown reaction or visibility')
    require(not op['shared'] or (pc==other and (cause.get('shared') or cause['kind']=='resolve')),
            'Disclose only explicitly shared reactions involving the player')
    prior = changes(state,actor,other)
    require(not any(x['because']==source for x in prior),'Duplicate reaction to one cause')
    blocked = limits(state,actor,other)
    if response in ('SET_LIMIT','LIFT_LIMIT'):
        scope = op.get('scope')
        require(scope in LIMITS and (scope in blocked)==(response=='LIFT_LIMIT'),
                'State a new boundary or lift an existing one')
        if response=='LIFT_LIMIT':
            last = next(x for x in reversed(prior) if x.get('scope')==scope)
            require(last['shared']==op['shared'],'Keep the original audience for a boundary change')
    else:
        require('scope' not in op, 'Only a boundary has a scope')
    if 'attraction' in EFFECTS[response]:
        ages = [p.get('age',(p.get('dossier') or {}).get('Identity',{}).get('age'))
                for p in (people[actor],people[other])]
        require(all(type(a) is int and a>=18 for a in ages),'Both participants must be confirmed adults')
        if response=='SHOWED_INTEREST':
            require(not {'FLIRTING','CONTACT'}.intersection(blocked+limits(state,other,actor)),
                    'Respect the existing boundary')
    return dict(actor=actor,other=other,because=source,response=response,shared=op['shared'],
                sequence=sequence,effects=dict(EFFECTS[response]),
                **({'scope':op['scope']} if 'scope' in op else {}))


def plan(state, who, person, op, now, pc):
    from social import short, token
    at = op['at']
    require(who!=pc and now is not None and isinstance(at,dict)
            and set(at)=={'day','local_time'} and type(at['day']) is int and minute(at)>now,
            'A plan needs a future campaign minute and an NPC')
    due = minute(at)
    require(token(op['goal']) and short(op['activity']) and
            shift(person,due).get('activity')==op['activity'],'Choose a goal on a recorded shift')
    require(not any(e['kind']=='plan' and e['actor']==who and e['due']==due
                    for e in state['events'].values()),'Conflicting plans at one minute')
    actor = state['actors'][who]
    result = dict(actor=who,due=due,activity=op['activity'],goal=op['goal'],
                  because=op['because'],original=actor['goal'],originalCause=actor.get('cause'))
    if 'recipient' in op:
        peer = op['recipient']
        require(peer!=who and peer in state['actors'] and
                peer in (person.get('public_contact') or {}).get('connections',[]),
                'Use an established contact link')
        result['recipient'] = peer
    return result


def due_plans(state, people, previous, now, action, turn, expire_before):
    """Process each recorded minute once. A crossing can queue a message, never deliver it."""
    from social import add, short
    if now is None or previous is None:
        return
    pending = sorted((e['due'],k) for k,e in state['events'].items()
                     if e['kind']=='plan' and previous<e['due']<=now and 'plan:'+k not in state['events'])
    for due,key in pending:
        expire_before(due)
        row = state['events'][key]
        who = row['actor']
        actor = state['actors'][who]
        npc = people.get(who)
        result = 'adopted'
        ref = 'plan:'+key
        target = row.get('recipient')
        if not active(npc) or npc.get('available') is False:
            result = 'inactive'
        elif shift(npc,due).get('activity') != row['activity']:
            result = 'shift_changed'
        elif (actor['goal'],actor.get('cause')) != (row['original'],row.get('originalCause')):
            result = 'superseded'
        elif not any(m['ref']==row['because'] for m in actor['memory']):
            result = 'forgotten'
        elif target is not None:
            recipient = people.get(target)
            card = (recipient or {}).get('public_contact') or {}
            channel = card.get('channel')
            if (recipient is None or recipient.get('identity_known') is False or card.get('identified') is False
                or not active(recipient) or recipient.get('available') is False or not short(channel)
                or target not in (npc.get('public_contact') or {}).get('connections',[])
                or (card.get('relay') or {}).get('available') is False
                or 'CONTACT' in limits(state,target,who)):
                result = 'unreachable'
            else:
                source = state['events'][row['because']]
                mid = 'message:'+key
                add(state,mid,'report',action,turn,memory=row['because'],sender=who,recipient=target)
                state['reports'][mid] = dict(sender=who,recipient=target,route=channel,status='queued',
                    text=source['text'],code=source['code'],root=source.get('root',row['because']))
                result = 'queued'
        add(state,ref,'decision',action,turn,minute=due,plan=key,actor=who,result=result)
        if result in ('adopted','queued'):
            actor.update(goal=row['goal'],cause=ref)


def inspect(snapshot, who=None):
    """Private projection. Each actor sees its own memories, plans and responses."""
    from social import perspective
    r = snapshot['records']
    state, pc, clock = r['social'], r['character']['id'], r['clock_state']
    now = minute(clock) if clock.get('local_time') else None
    views = {}
    for npc in r['npcs']['records']:
        key = npc['id']
        if who is not None and who!=key:
            continue
        view = perspective(state,key)
        from journeys import outlook
        journey=outlook(r,key)
        if journey:
            view['journey']=journey
        view['shift'] = shift(npc,now) if active(npc) else {}
        view['plans'] = sorted([dict(id=k,**e) for k,e in state['events'].items()
            if e['kind']=='plan' and e['actor']==key and 'plan:'+k not in state['events']],key=lambda e:e['due'])
        view['decisions'] = sorted([e for e in state['events'].values()
            if e['kind']=='decision' and e['actor']==key],key=lambda e:e['minute'])[-5:]
        view['ties'] = {}
        for other in sorted({e['other'] for e in state['events'].values()
                             if e['kind']=='interaction' and e['actor']==key}):
            base = {}
            if other==pc:
                for k in ('trust','respect','loyalty','rivalry','attraction'):
                    v = npc.get(k,((npc.get('public_contact') or {}).get('metrics') or {}).get(k))
                    if type(v) is int and 0<=v<=100:
                        base[k] = v
            history = changes(state,key,other)
            view['ties'][other] = dict(scores=scores(state,key,other,base),limits=limits(state,key,other),
                                       recent=history[-5:])
        if not active(npc) or npc.get('available') is False:
            intent = 'INACTIVE'
        elif view['shift'].get('activity','').lower() in ('rest','sleep'):
            intent = 'REST'
        elif view['open']:
            intent = 'REVIEW_COMMITMENT'
        elif view['goal']!='NO_AGENDA':
            intent = view['goal']
        else:
            intent = 'FOLLOW_SHIFT' if 'activity' in view['shift'] else 'NO_AGENDA'
        view['intent'] = intent
        views[key] = view
    require(who is None or who in views,'Unknown NPC')
    return dict(checkpoint=snapshot['sha256'],minute=now,actors=views)

