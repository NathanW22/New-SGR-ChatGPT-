"""Automatic reputation effects. Uses campaign minutes, never wall time or prose inference."""
from campaign_save import digest, require
from social_life import limits
from world_sim import active

# Directed changes toward the PC. Direct subject row pinned to the reviewed
# state-engine fixture. Other rows are release rules, separate from manual ops.
RULES = {
    'PC_BETRAYED_ME': (dict(trust=-12, loyalty=-8, respect=-4, rivalry=6), -3),
    'SAW_BETRAYAL': (dict(trust=-6, respect=-3), -2),
    'SAW_ALLY_BETRAYED': (dict(trust=-8, respect=-4), -2),
    'HEARD_BETRAYAL': (dict(trust=-3, respect=-1), -1),
    'HEARD_SECONDHAND': (dict(trust=-1), 0),
    'HEARD_DISPUTED': ({}, 0),
}
DELAY = 5
HOPS = 2


def _links(npc):
    return (npc.get('public_contact') or {}).get('connections') or []


def _route(state, people, sender, peer):
    a, b = people.get(sender), people.get(peer)
    for person in (a,b):
        if not active(person) or person.get('available') is False or person.get('identity_known') is False:
            return None
        card = person.get('public_contact') or {}
        if card.get('identified') is False or (card.get('relay') or {}).get('available') is False:
            return None
    if (peer not in _links(a) or 'CONTACT' in limits(state,peer,sender)
            or 'CONTACT' in limits(state,sender,peer)):
        return None
    channel = (b.get('public_contact') or {}).get('channel')
    return channel if isinstance(channel,str) and 0<len(channel.strip())<=360 else None


def _key(prefix,root,peer):
    return prefix+':'+digest([root,peer])[:32]


def _apply(state, root, who, ref, response, action, turn, shared=False):
    from social import add
    pc = state['events'][root]['offender']
    effects, change = RULES[response]
    actor = state['actors'][who]
    if change:
        prior = actor['reliability'].get(pc,0)
        actor['reliability'][pc] = max(-5, min(5, prior+change))
    if response=='PC_BETRAYED_ME':
        actor.update(goal='VERIFY_CLAIMS',cause=root)
    # A report recipient learned a claim. They never join the original witnesses.
    add(state,_key('impact',root,who),'interaction',action,turn,
        actor=who,other=pc,because=ref,incident=root,response=response,
        effects=dict(effects),sequence=len(state['events'])+64,shared=shared)


def _spread(state, people, root, sender, memory, when, depth, action, turn):
    from social import add
    if depth>=HOPS:
        return
    origin = state['events'][root]
    reports=state['reports']
    for peer in sorted(set(_links(people[sender]))):
        key=_key('news',root,peer)
        if (peer in origin['witnesses'] or peer not in state['actors'] or key in reports
                or peer==sender or peer==origin.get('offender')):
            continue
        if origin['kind']=='retract':
            original=reports.get(_key('news',origin['origin'],peer),{})
            if original.get('status') not in ('queued','delivered'):
                continue
        route=_route(state,people,sender,peer)
        if not route:
            continue
        add(state,key,'report',action,turn,memory=memory,sender=sender,recipient=peer)
        reports[key]=dict(sender=sender,recipient=peer,route=route,status='queued',
                          code=state['events'][memory]['code'] if 'offender' not in origin else 'BETRAYAL',
                          text=origin['text'],root=root,
                          due=when+DELAY,depth=depth+1,automatic=True)


def betrayal(state, people, pc, op, turn, action, now):
    from social import add, remember, short
    key,target,seen=op['id'],op['target'],op['witnesses']
    require(now is not None and isinstance(target,str) and target!=pc and active(people.get(target))
            and short(op['text']) and isinstance(seen,list) and pc not in seen
            and all(isinstance(w,str) and active(people.get(w)) for w in seen)
            and len(set(seen))==len(seen),'Confirm the target, clock and actual NPC witnesses')
    # A clandestine act can have no NPC witnesses, including the injured party.
    add(state,key,'observe',action,turn,code='BETRAYAL',text=op['text'],witnesses=[pc,*seen],
        shared=True,offender=pc,target=target,minute=now)
    for who in [pc,*seen]:
        remember(state,who,'BETRAYAL',key)
    for who in sorted(seen,key=lambda w:(w!=target,w)):
        ally=target in _links(people[who]) or who in _links(people[target])
        response='PC_BETRAYED_ME' if who==target else 'SAW_ALLY_BETRAYED' if ally else 'SAW_BETRAYAL'
        _apply(state,key,who,key,response,action,turn,shared=True)
        _spread(state,people,key,who,key,now,0,action,turn)


def tick(state, people, now, action, turn):
    """Settle due hops in chronological order, including a long trip in one turn."""
    from social import add, remember
    if now is None:
        return
    for _ in range(HOPS):
        pending=sorted((m['due'],k) for k,m in state['reports'].items()
                       if m.get('automatic') and m['status']=='queued' and m['due']<=now)
        if not pending:
            break
        for due,key in pending:
            msg=state['reports'][key]
            sender,peer,root=msg['sender'],msg['recipient'],msg['root']
            ref=_key('arrival',root,peer)
            ok=_route(state,people,sender,peer)==msg['route']
            origin = state['events'][root]
            if origin['kind'] == 'retract':
                previous = state['reports'].get(_key('news', origin['origin'], peer), {})
                ok = ok and previous.get('status') == 'delivered'
            status='delivered' if ok else 'failed'
            msg.update(status=status,receipt=ref,acknowledged=False)
            add(state,ref,'receipt',action,turn,report=key,status=status,minute=due)
            if not ok:
                continue
            if 'offender' not in state['events'][root]:
                code='HEARD_'+state['events'][root]['code']
                state['events'][ref].update(witnesses=[peer],sender=sender,root=root,
                                            code=code,text=msg['text'])
                remember(state,peer,code,ref,react=False)
                state['events'][ref]['credible'] = state['actors'][peer]['reliability'].get(sender,0)>=0
                if state['events'][ref]['credible']:
                    _spread(state,people,root,peer,ref,due,msg['depth'],action,turn)
                continue
            state['events'][ref].update(witnesses=[peer],sender=sender,root=root,
                                        code='HEARD_BETRAYAL',text=msg['text'])
            remember(state,peer,'HEARD_BETRAYAL',ref)
            disputed=state['actors'][peer]['reliability'].get(sender,0)<0
            response=('HEARD_DISPUTED' if disputed else
                      'HEARD_BETRAYAL' if msg['depth']==1 else 'HEARD_SECONDHAND')
            _apply(state,root,peer,ref,response,action,turn)
            if not disputed:
                _spread(state,people,root,peer,ref,due,msg['depth'],action,turn)


def validate_impact(state, key, row):
    events=state['events']
    root,who,ref=row['incident'],row['actor'],row['because']
    source,origin=events.get(ref,{}),events.get(root,{})
    response=row.get('response')
    direct=ref==root
    require(key==_key('impact',root,who) and response in RULES and
            origin.get('kind')=='observe' and origin.get('offender')==row['other']!=who and
            who in state['actors'] and who in source.get('witnesses',[]) and
            row['shared'] is direct and row['effects']==RULES[response][0] and
            row['turn']==source['turn'] and row['action']==source['action'] and
            type(row['sequence']) is int and
            (response=='PC_BETRAYED_ME')==(direct and origin['target']==who) and
            (not response.startswith('HEARD_') if direct else
             response.startswith('HEARD_') and source.get('root')==root and
             source['kind']=='receipt' and source['status']=='delivered'),
            'Invalid derived social effect')


def validate_routes(state):
    events=state['events']
    for root,e in events.items():
        if e['kind']=='observe' and 'offender' in e:
            require(e['target'] in state['actors'] and e['offender'] in e['witnesses'] and
                    all(_key('impact',root,w) in events for w in e['witnesses'] if w!=e['offender']),
                    'Incomplete betrayal')
    for key,m in state['reports'].items():
        if not m.get('automatic'):
            continue
        root,who=m['root'],m['recipient']
        origin=events[root]
        source=events[events[key]['memory']]
        result=m['status']
        require(key==_key('news',root,who) and m['depth'] in (1,2) and who not in origin['witnesses']
                and m['sender'] in source['witnesses'] and m['text']==origin['text']
                and source.get('root',events[key]['memory'])==root
                and m['due']==source['minute']+DELAY==origin['minute']+DELAY*m['depth']
                and result in ('queued','failed','delivered')
                and (_key('impact',root,who) in events)==(result=='delivered' and 'offender' in origin),
                'Invalid reputation route')
        if result!='queued':
            receipt=events[m['receipt']]
            require(receipt['report']==key and receipt['status']==result and receipt['minute']==m['due'],
                    'Invalid automatic receipt')


def cues(state, who, turn=None):
    """Private narrator cues for a single participant. No graph, scores or hidden goals."""
    require(who in state['actors'],'Unknown participant')
    rows=[]
    truces={e['other']:e['turn'] for e in sorted(
        (e for e in state['events'].values() if e.get('response')=='TRUCE' and e['actor']==who),
        key=lambda e:e['turn'])}
    for event in state['events'].values():
        if 'incident' not in event or event['actor']!=who or turn is not None and event['turn']!=turn:
            continue
        if truces.get(event['other'],-1)>event['turn']:
            continue
        response=event['response']
        source=state['events'][event['because']]
        rows.append(dict(turn=event['turn'],basis='reported' if response.startswith('HEARD_') else 'witnessed',
                         account=source['text'],stance={
            'PC_BETRAYED_ME':'Personally wronged. May require proof before relying on the player.',
            'SAW_ALLY_BETRAYED':'Saw an ally wronged. Protective of that connection.',
            'SAW_BETRAYAL':'Saw the act. More guarded about promises.',
            'HEARD_BETRAYAL':'Heard one account. Wary, without firsthand proof.',
            'HEARD_SECONDHAND':'Heard it secondhand. Slightly more cautious.',
            'HEARD_DISPUTED':'Distrusts the source. No change in standing.',
        }[response]))
    return sorted(rows,key=lambda x:(x['turn'],x['account']))[-3:]


def draft(snapshot, intent, target, text, witnesses):
    """A settled act with a confirmed audience. No inference from a line of dialogue."""
    from decision import choose
    selected=intent['decision']
    slot=selected['slot']
    require(selected['resolver'] in ('story','social') and
            intent==choose(snapshot,slot,selected['label'] if slot==7 else None),
            'Use an unresolved, current story or social choice')
    op=dict(id='breach-'+digest(intent)[:32],op='betrayal',target=target,
            text=text,witnesses=witnesses)
    return dict(intent,outcome=dict(social_updates=[op]))


def project(save, snapshot, intent, actor=None):
    """Use the actual transaction in preview mode, without demanding the prose first."""
    import copy
    from campaign_save import commit,load
    proposal=copy.deepcopy(intent)
    require(proposal['checkpoint']==snapshot['sha256'] and
            proposal['decision']['resolver'] in ('story','social'),
            'Use a current story or social decision')
    outcome=proposal.setdefault('outcome',{})
    require(set(outcome)<= {'social_updates','scene'},'Use full preview for multi-system decisions')
    if 'scene' not in outcome:
        outcome['scene']=dict(prose='Unwritten.',objective='Unwritten.',
                              choices=[f'Unwritten {i}' for i in range(6)])
    simulated=commit(save,proposal,preview=True)
    require(load(save)['sha256']==snapshot['sha256'],'Save changed during projection')
    r=simulated['records']
    state=r['social']
    turn=r['clock_state']['turn']
    result=dict(checkpoint=snapshot['sha256'],previewOnly=True,clock=r['clock_state'],
                witnessed=[dict(actor=e['actor'],reaction=e['response'])
                           for e in state['events'].values() if 'incident' in e and
                           e['turn']==turn and e['shared']])
    if actor is not None:
        result['actorPerspective']=cues(state,actor)
        from impressions import view
        if view(state,actor):
            result['impression']=view(state,actor)
    return result
