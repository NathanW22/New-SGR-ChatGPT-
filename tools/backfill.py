"""Additive migrations of authoritative folder records. Run only in a staged copy."""
from copy import deepcopy
from campaign_save import envelope, require, validate


def verify_preserved(before, after, path='records'):
    if isinstance(before, dict):
        require(isinstance(after, dict) and before.keys() <= after.keys(), 'Lost keys at ' + path)
        for k, v in before.items():
            verify_preserved(v, after[k], path + '.' + k)
    elif isinstance(before, list):
        require(isinstance(after, list) and len(before) == len(after), 'Changed list at ' + path)
        for i, v in enumerate(before):
            verify_preserved(v, after[i], f'{path}[{i}]')
    else:
        require(type(before) is type(after) and before == after, 'Changed value at ' + path)


def complete_sheet(n):
    """Only copy existing facts into the corresponding missing private sheet slots."""
    d = n.get('dossier', {})
    if not isinstance(d, dict) or n.get('identity_known') is False or n.get('name') is None:
        return []
    changes = []
    for source, group, field in (
            ('name', 'Identity', 'name'), ('species', 'Identity', 'species'),
            ('age', 'Identity', 'age'), ('sex', 'Identity', 'sex'),
            ('homeland', 'Identity', 'homeland'), ('occupation', 'Economy', 'occupation'),
            ('class', 'Progression', 'class'), ('wing', 'Faction', 'division'),
            ('stage', 'Faction', 'stage')):
        value = n.get(source)
        if (not isinstance(d.get(group, {}), dict) or field in d.get(group, {})
                or not (type(value) is int and source == 'age' and value > 0
                        or isinstance(value, str) and value.strip() and source != 'age')):
            continue
        if 'Inventory' in d and group not in d:
            # Keep Inventory last, even when a whole section was absent.
            items = d.pop('Inventory')
            d[group] = {}
            d['Inventory'] = items
        d.setdefault(group, {})[field] = value
        changes.append(group + '.' + field)
    if changes:
        n['dossier'] = d
    return changes


def migrate(snapshot):
    r = deepcopy(snapshot['records'])
    changes = []
    people = r['npcs'].get('records', [])
    ids = [r['character']['id']] + [p.get('id') for p in people]
    require(all(isinstance(i, str) and i.strip() for i in ids) and len(set(ids)) == len(ids),
            'Ambiguous character IDs. Resolve before rebuilding.')
    for p in people:
        added = complete_sheet(p)
        if added:
            changes.append('Restored existing facts for ' + p['id'] + ' in ' + ', '.join(added))
    from appearance import resolve
    # Add only absent subjects. Never refresh an old portrait from current private state.
    present = r.get('appearance', {}).get('characters', {})
    missing = set(ids) - present.keys()
    if missing or 'appearance' not in r:
        observed = {p['id']: {'observed': False} for p in people if p['id'] in missing
                    and (p.get('identity_known') is False or p.get('visibility', 'public') not in
                         ('public', 'player', 'observed') or (p.get('public_contact') or {}).get('identified') is False)}
        new = resolve(r, updates=observed)
        ledger = r.setdefault('appearance', {'schema': 1, 'characters': {}})
        require(ledger.get('schema') == 1, 'Unsupported appearance ledger')
        for k in sorted(missing):
            ledger.setdefault('characters', {})[k] = new['characters'][k]
        changes.append(f'Initialized {len(missing)} missing appearance records')
    if 'world_sim' not in r and r['clock_state'].get('local_time') is not None:
        from world_sim import minute
        # No simulation during updates. The next real turn evaluates schedules.
        r['world_sim'] = dict(schema=1, cursor=minute(r['clock_state']), activities={},
                              events=[], threads={}, trust={}, reports=[])
        changes.append('Initialized world ledger at the saved minute without replaying time')
    from social import seed
    if 'social' not in r:
        r['social'] = seed(r)
        changes.append('Indexed existing knowledge and goals for '+str(len(people))+' contacts without advancing the campaign')
    else:
        count = len(r['social']['actors'])
        seed(r, r['social'])
        if len(r['social']['actors']) != count:
            changes.append('Restored missing social index entries')
    if 'progression' not in r:
        from progression import seed as seed_progression
        r['progression']=seed_progression(r)
        changes.append('Initialized progression from recorded level, XP and AP where available. No historical rewards or equipment inferred.')
    if 'factions' not in r:
        from factions import seed as seed_factions
        r['factions']=seed_factions(r)
        changes.append('Initialized verified faction balances. No retroactive payouts or assumed allegiances.')
    if 'flight' not in r:
        from flight import seed as seed_flight
        r['flight']=seed_flight(r)
        changes.append('Initialized flight records from owned assets. No berth, hires or journeys inferred.')
    if not changes:
        return snapshot, []
    verify_preserved(snapshot['records'], r)
    validate(r)
    return envelope(r, snapshot['revision'], snapshot['actions']), changes


def review(records):
    """Keep unresolved work separate from public knowledge and from the action ledger."""
    result = []
    for n in records['npcs'].get('records', []):
        d = n.get('dossier') or {}
        if n.get('identity_known') is False or n.get('name') is None:
            policy = 'Preserve unidentified subject. Wait for an earned reveal.'
        elif n.get('canon') or n['id'] in ('san_hill', 'mace_windu'):
            policy = 'Verify era and existing canon before completing this profile.'
        else:
            policy = 'Lock known facts and verify generated additions against the current scene before reuse.'
        missing = [k for k in ('Identity', 'History', 'Progression', 'Economy', 'Faction',
                   'Appearance', 'Psychology', 'Relationships', 'Schedule', 'Known contacts', 'Inventory') if k not in d]
        if missing:
            result.append(dict(id=n['id'], sections=missing, rule=policy))
    return result
