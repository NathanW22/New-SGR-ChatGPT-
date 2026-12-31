"""Local encounters and appointment windows. Only a confirmed cast establishes presence."""
import re
from campaign_save import require, digest
from world_sim import active, minute


def cast(records):
    ctx = records['context_pack']
    if ctx.get('cast_turn') != records['clock_state']['turn']:
        return set()
    ids = ctx.get('scene_cast', [])
    require(isinstance(ids, list) and all(isinstance(k, str) for k in ids)
            and len(ids) == len(set(ids)), 'Invalid scene attendance')
    return set(ids)


def present(records):
    ids = cast(records)
    people = {n['id']:n for n in records['npcs']['records']}
    for who in ids:
        n = people.get(who)
        require(active(n) and n.get('available') is not False, 'Unavailable scene participant')
        place = n.get('locationId') or n.get('location')
        require(not place or place == records['context_pack']['loc'],
                'Scene participant is elsewhere')
    return ids


def totals(state, who):
    row = state.get('journeys', {}).get(who, {})
    return dict(xp=row.get('earned_xp', 0), projects=row.get('completed_projects', 0),
                jobs=len(row.get('jobs', [])), accolades=list(row.get('accolades', [])))


def since(state, who, last):
    now = totals(state, who)
    was = last['career']
    return dict(**{k:now[k]-was[k] for k in ('xp','projects','jobs')},
                accolades=[a for a in now['accolades'] if a not in was['accolades']])


def window(meeting):
    match = re.fullmatch(r'Day\s+([1-9]\d*)\s+((?:[01]\d|2[0-3]):[0-5]\d)',str(meeting),re.I)
    if match:
        return minute(dict(day=int(match[1]),local_time=match[2]))


def settle(records, old, action, leaving=()):
    state = records['world_sim']
    ctx = records['context_pack']
    clock = records['clock_state']
    here = present(records)
    prior = cast(old).difference(leaving)
    spoke = ctx.get('scene_spoke', [])
    require(isinstance(spoke,list) and all(isinstance(k,str) and k in here for k in spoke)
            and len(set(spoke)) == len(spoke), 'Direct exchange needs a present participant')
    stamp = dict(day=clock['day'], turn=clock['turn'], time=clock['local_time'],
                 location=ctx['loc'], action=action)
    for who in sorted(here):
        index = state.setdefault('encounters', {})
        row = index.setdefault(who, {})
        entering = who not in prior or not row
        if entering:
            if row:
                row['previous'] = row['last']
                row['away'] = since(state, who, row['last'])
            row.setdefault('first', stamp)
            row['entry'] = stamp
            state['events'].append(dict(kind='scene_entry', npc=who, **stamp))
        row['last'] = dict(**stamp, career=totals(state, who))
        if who in spoke:
            row['exchange'] = stamp
    start = minute(old['clock_state']) if old['clock_state'].get('local_time') else state['cursor']
    for m in records['missions']['records']:
        at = window(m.get('meeting'))
        if (at is None or not start <= at < state['cursor'] or m.get('status') != 'active'
                or not m.get('id')):
            continue
        key = digest([m['id'],at])
        receipts = state.setdefault('appointments', {})
        if key not in receipts:
            # A schedule proves neither attendance nor mission failure.
            receipts[key] = dict(mission=m['id'], minute=at, action=action, status='elapsed')
            state['events'].append(dict(kind='appointment_elapsed', id=key, minute=at, action=action))


def recall(records, who):
    state = records.get('world_sim', {})
    row = state.get('encounters', {}).get(who)
    if not row:
        return {}
    inside = who in cast(records)
    previous = row.get('previous') if inside else row['last']
    answer = {'lastShared':{k:v for k,v in row['last'].items() if k!='career'}}
    if 'exchange' in row:
        answer['lastExchange'] = row['exchange']
    if previous:
        answer['beforeEntry'] = {k:v for k,v in previous.items() if k!='career'}
        answer['changesWhileAway'] = row['away'] if inside else since(state, who, previous)
    return answer


def validate(records):
    state = records['world_sim']
    people = {n['id'] for n in records['npcs']['records']}
    for who, row in state.get('encounters', {}).items():
        require(who in people and row['first']['turn'] <= row['entry']['turn']
                <= row['last']['turn'] <= records['clock_state']['turn']
                and ('previous' not in row or row['previous']['turn'] < row['entry']['turn']),
                'Invalid encounter chronology')
    for key, row in state.get('appointments', {}).items():
        require(key == digest([row['mission'],row['minute']]) and row['minute'] < state['cursor']
                and row['status']=='elapsed', 'Invalid appointment receipt')

