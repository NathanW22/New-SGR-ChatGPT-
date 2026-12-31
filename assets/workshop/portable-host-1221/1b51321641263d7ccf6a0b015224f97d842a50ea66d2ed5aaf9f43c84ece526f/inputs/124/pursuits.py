"""A lead is a private, time-limited opportunity at a previously shared place."""
from campaign_save import require, digest
from encounters import cast
from journeys import eligible
from world_sim import minute, schedule
from social_life import limits
from transit import DUTIES, Travel, intervals

MOTIVES = {'VERIFY_CLAIMS':'verify', 'PROTECT_PC':'protect', 'PROTECT_FAMILY':'protect',
           'OPPOSE_PC':'oppose', 'DEMAND_ASSURANCE':'verify', 'INVESTIGATE':'verify'}
FIRM = {'witnessed', 'corroborated'}
OPEN = {'waiting', 'searching', 'window'}
CLOSED = {'missed', 'met', 'abandoned', 'expired'}
HORIZON = 1440
WINDOW = 30

SEARCH = 20


def decision(motive, evidence, route):
    """No pursuit decision establishes identity or authorizes an attack."""
    if motive not in MOTIVES.values() or evidence not in FIRM | {'reported','suspected','conflicting'}:
        return 'abandon'
    if evidence not in FIRM:
        return 'verify'
    return motive if route else 'wait'


def motive_for(actor, belief):
    goal = actor.get('goal')
    if goal in MOTIVES:
        return MOTIVES[goal]
    if goal in ('PURSUE_OBJECTIVE','NO_AGENDA'):
        if actor.get('objective') == 'Protect family':
            return 'protect'
        if belief.get('contrast') or actor.get('objective') == 'Find a missing friend':
            return 'verify'
    return None


def located(npc, place):
    # Unknown geography is never permission to move a character.
    return bool(place and (npc.get('locationId') or npc.get('location')) == place)


def safe(npc):
    return bool(npc and eligible(npc))


def stamp(row, state, when, action, reason):
    row.update(state=state, changed=when, action=action, reason=reason)


def advance(r, old, action, occupied, transit=None):
    """Resolve once, after social delivery. Never simulate a new lead backwards."""
    w, s = r['world_sim'], r['social']
    book = w.get('pursuits', {})
    beliefs = s.get('impressions', {})
    travel=Travel(r,old,action,occupied,transit) if transit or 'transit' in w else None
    if not beliefs and not book:
        if travel:
            travel.finish()
        return
    now = w['cursor']
    start = minute(old['clock_state']) if old['clock_state'].get('local_time') else now
    prior = old.get('world_sim', {})
    people = {n['id']:n for n in r['npcs']['records']}
    before = {n['id']:n for n in old['npcs']['records']}
    current = cast(r)
    pc = r['character']['id']
    bank = None
    restricted = set()
    for e in s['events'].values():
        if e.get('kind')=='interaction' and e.get('scope') in ('CONTACT','VISITS'):
            if pc in (e['actor'],e['other']):
                restricted.add(e['other'] if pc==e['actor'] else e['actor'])
    for who in sorted(book.keys() | beliefs.keys()):
        n = people.get(who)
        last = prior.get('encounters',{}).get(who,{}).get('last')
        belief = beliefs.get(who,{})
        proof = belief.get('evidence',{})
        kind = proof.get('basis')
        motive = motive_for(s['actors'].get(who,{}), belief)
        relevant = (last and proof.get('deed') in ('intimidation','brutality')
                    and proof['learned'] > last['turn'] and safe(n)
                    and (who not in restricted or not any(set(limits(s,a,b)) & {'VISITS','CONTACT'}
                                for a,b in ((who,pc),(pc,who)))))
        row = book.get(who)
        if row and row['state'] in OPEN:
            if not relevant or not motive or kind in ('withdrawn','challenged','distrusted'):
                stamp(row,'abandoned',now,action,'lead withdrawn or no longer actionable')
                continue
            if now >= row['expires']:
                # Resolve the part of the journey that fits before the deadline.
                # A skipped day cannot strand someone who would have reached a stop.
                if (travel and who not in travel.personal and row['state']!='window'
                        and proof==row['proof'] and motive==row['motive']):
                    travel.move(who,row['place'],row['id'],row['expires'])
                    travel.used.discard(who)
                stamp(row,'expired',row['expires'],action,'lead expired')
        if not relevant or not motive or decision(motive,kind,True)=='abandon':
            continue
        entry=prior['encounters'][who]['entry']
        if last['location'] != entry['location']:
            if row and row['state'] in OPEN:
                stamp(row,'abandoned',now,action,'shared place changed')
            continue
        key = digest([who,entry['action'],proof,motive])
        if not row or row['id'] != key:
            if who in current:
                if row and row['state'] in OPEN:
                    stamp(row,'abandoned',now,action,'new information at entry')
                continue
            if bank is None:
                from trait_lab import read
                bank = read()
            # The clerk's training affects time to check a report, never proof.
            quote = bank.quote(bank.build('agent','npc'), [], 'uncertain', 'verify',
                               'minutes', SEARCH, measures=bank.evidence(r,who))
            row = dict(id=key, since=now, expires=now+HORIZON, place=last['location'],
                       origin=entry['action'], proof=dict(proof), motive=motive,
                       cost=quote['proposed'], spent=0, bank=quote['pin'],
                       rules=[x['id'] for x in quote['sources']])
            stamp(row,'waiting',now,action,'new lead')
            book[who] = row
            continue
        if row['state'] in CLOSED:
            continue
        if row['state']=='window' and now >= row['until']:
            stamp(row,'missed',row['until'],action,'window passed')
            continue
        if who in current:
            stamp(row,'met',now,action,'confirmed scene entry')
            receipt = reunion_receipt(r, who, row)
            if receipt:
                row['reunion'] = receipt
            continue
        arrived=None
        if who not in occupied and safe(before.get(who)) and not (travel and who in travel.personal):
            if all(located(person,row['place']) for person in (n,before[who])):
                arrived=start
            elif travel and row['state']!='window':
                arrived=travel.move(who,row['place'],row['id'],row['expires'])
        if arrived is None:
            if row['state']=='window':
                stamp(row,'missed',now,action,'unavailable at the lead')
            elif row['state']!='waiting' or row['reason']!='no local access':
                stamp(row,'waiting',now,action,'no local access')
            continue
        if row['state']=='window':
            if not any(a<=now%1440<b and task.casefold() in DUTIES for a,b,task in schedule(n)):
                stamp(row,'missed',now,action,'duty changed')
            continue
        if now==start:
            continue
        for left,right,boundary in intervals(before[who],n,arrived,now):
            used = min(right-left, row['cost']-row['spent'])
            row['spent'] += used
            if row['spent'] < row['cost']:
                stamp(row,'searching',right,action,'checking the last shared place')
                continue
            at = left + used
            row['until'] = min(at+WINDOW,boundary,row['expires'])
            stamp(row,'window',at,action,decision(motive,kind,True))
            if now >= row['until']:
                stamp(row,'missed',row['until'],action,'window passed')
            break
    if travel:
        travel.finish()
    if book:
        w['pursuits'] = book


def opportunities(r):
    # An opening is not a scene entry. Never publish a roster to the player.
    result = []
    for who in sorted(r.get('world_sim', {}).get('pursuits', {})):
        cue = hook(r,who)
        if cue and cue['status']=='possible':
            result.append(dict(actor=who, **cue))
        if len(result)==2:
            break
    return result


def validate(r):
    w=r['world_sim']
    if not w.get('pursuits'):
        return
    by_actor = {}
    for event in w["events"]:
        if event.get("kind") in ("scene_entry","arrival"):
            by_actor.setdefault(event["npc"],[]).append(event)
    origins = {(e['npc'],e['action']): e['location'] for e in w['events']
               if e.get('kind')=='scene_entry'}
    for who,row in w['pursuits'].items():
        proof=row['proof']
        if 'reunion' in row:
            receipt=row['reunion']
            require(row['state']=='met' and isinstance(receipt,dict)
                    and origins.get((who,row['action']))==row['place']
                    and receipt==reunion_receipt(r,who,row,by_actor.get(who,[]))
                    and receipt['turn']<=r['clock_state']['turn'],
                    'Invalid reunion receipt')
        require(who in w.get('encounters',{}) and row['motive'] in MOTIVES.values()
                and origins.get((who,row['origin']))==row['place']
                and proof['deed'] in ('brutality','intimidation')
                and proof['basis'] in FIRM | {'reported','suspected','conflicting'}
                and row['id']==digest([who,row['origin'],proof,row['motive']])
                and isinstance(row['bank'],str) and len(row['bank'])==64
                and isinstance(row['rules'],list) and len(row['rules'])<=2
                and (row['cost']==SEARCH or row['rules'])
                and row['state'] in OPEN|CLOSED and row['since']<=row['changed']<=w['cursor']
                and row['expires']==row['since']+HORIZON
                and all(type(row[k]) is int for k in ('cost','spent','changed','since','expires'))
                and 0<=row['spent']<=row['cost']<=SEARCH and row['cost']*4>=SEARCH*3
                and (row['state'] not in OPEN or (
                    w['cursor']<row['expires']
                    and proof==r['social']['impressions'][who]['evidence']
                    and w['encounters'][who]['entry']['action']==row['origin']))
                and (row['state'] not in ('waiting','searching') or row['spent']<row['cost'])
                and (row['state']!='window' or row['spent']==row['cost']
                     and w['cursor']<row['until']<=min(row['expires'],row['changed']+WINDOW)
                     and row['reason']==decision(row['motive'],proof['basis'],True)),
                'Invalid pursuit ledger')


def reunion_receipt(r, who, row, events=None):
    """Freeze a private approach at entry. A trip must end at this meeting."""
    w = r['world_sim']
    if events is None:
        events = w['events']
    entry = next((e for e in reversed(events) if e['kind']=='scene_entry'
                  and e['npc']==who and e['action']==row['action']), None)
    if not entry or entry['location'] != row['place'] or row['action']==row['origin']:
        return None
    cue = dict(turn=entry['turn'], day=entry['day'],
               approach=decision(row['motive'],row['proof']['basis'],True))
    arrivals = [e for e in events if e['kind']=='arrival' and e['npc']==who
                and row['since'] <= e['minute'] <= row['changed']]
    matched = [e['leg'] for e in arrivals if e['leg']['purpose']==row['id']]
    if matched:
        last = matched[-1]
        routes = w['transit']['routes']
        if (arrivals[-1]['leg'] != last or routes[last['edge']]['to'] != row['place']
                or any(leg['depart'] < row['since'] for leg in matched)):
            return None
        cue.update(arrival=last['pin'], journey='delayed' if any(
            leg['delay'] for leg in matched) else 'on_time')
    return cue


def allows_reunion(journey, confirmed, used):
    return confirmed and not used and journey in ('local','on_time','delayed')


def hook(r, who):
    """The immutable entry turn is the use boundary. A preview cannot spend it."""
    w = r.get('world_sim',{})
    row = w.get('pursuits',{}).get(who)
    if not row:
        return
    if row['state']=='met':
        receipt = row.get('reunion')
        if not receipt:
            return
        entry = w['encounters'][who]['entry']
        confirmed = (who in cast(r) and entry['action']==row['action']
                     and row['place']==r['context_pack']['loc'])
        journey = receipt.get('journey','local')
        if allows_reunion(journey,confirmed,receipt['turn']!=r['clock_state']['turn']):
            cue = dict(status='met', approach=receipt['approach'])
            if journey!='local':
                cue['journey']='delayed en route' if journey=='delayed' else 'travelled to check the lead'
            return cue
    if row['state']=='window' and row['place']==r['context_pack']['loc']:
        from public_events import blocked
        if not blocked(r):
            return dict(status='possible', approach=row['reason'])



def exercise(root, identity='recognized', goal='PROTECT_PC', duty='patrol'):
    """An isolated witness and one shared location. No campaign input."""
    from campaign_save import atomic, commit, envelope, load, SNAPSHOT
    from demo_campaign import create
    from ninth_berth import proposal
    from social import seed
    create(root)
    r=load(root)['records']
    n=r['npcs']['records'][0]
    n.update(locationId=r['context_pack']['loc'], agenda_code=goal,
             world_schedule=[dict(start=0,end=1440,activity=duty)])
    r['social']=seed(r)
    atomic(root/SNAPSHOT,envelope(r,0,{}))
    p=proposal(load(root),'met','The dispatcher takes the service lift.')
    ctx=p['records']['context_pack']
    ctx.update(scene_cast=['dispatcher'], cast_turn=ctx['turn'])
    snap=commit(root,p)
    p=proposal(snap,'account','The watch changes.')
    p['social_updates']=[dict(op='account', id='watch', witness='dispatcher',
        case='stairs', deed='intimidation', identity=identity, share=False)]
    return commit(root,p)


def demo():
    from tempfile import TemporaryDirectory
    from pathlib import Path
    from campaign_save import commit
    from decision import elapse
    from ninth_berth import proposal
    results=[]
    with TemporaryDirectory() as tmp:
        for path in ('meet','miss','correct','uncertain','busy'):
            root=Path(tmp)/path
            s=exercise(root, 'suspected' if path=='uncertain' else 'recognized',
                       duty='training' if path=='busy' else 'patrol')
            p=proposal(s,'elapsed','The next shift starts.')
            for field in ('clock_state','context_pack'):
                elapse(p['records'][field],60 if path=='miss' else 20)
            if path=='correct':
                p['social_updates']=[dict(op='retract',id='wrong',origin='watch',
                                          witness='dispatcher',share=False)]
            r=commit(root,p)
            opening=opportunities(r['records'])
            if opening and path=='meet':
                p=proposal(r,'entry','The dispatcher steps through the door.')
                ctx=p['records']['context_pack']
                ctx.update(scene_cast=['dispatcher'],cast_turn=ctx['turn'])
                r=commit(root,p)
            row=r['records']['world_sim']['pursuits']['dispatcher']
            results.append(dict(branch=path, status=row['state'], opening=opening,
                                cue=hook(r['records'],'dispatcher')))
    return dict(exercise='The returning dispatcher',previewOnly=True,branches=results)
