"""Faction contracts and exchanges for a linked campaign. All effects share the turn commit."""
import copy
import json
from pathlib import Path
from campaign_save import require
from progression import owned, issue_name
from corellia import KIT, local
from faction_gear import CATALOG, SIGNATURES

NAMES = json.loads(Path(__file__).with_name('faction_names.json').read_text())
TIERS = [(80, 'Master', 30), (55, 'Elite', 30), (30, 'Veteran', 20),
         (15, 'Member', 10), (5, 'Initiate', 0), (-9, 'Neutral', 0),
         (-29, 'Rival', -10), (-100, 'Hostile', -20)]
# Only goods with real slot bonuses. Prices use the standing before this action.
# Generic goods: registered names only (GEAR/registry), neutral kit any
# desk may sell. No saber/Force goods here; those stay desk/canon items.
# Prices anchor to bonus (roughly 75-500 credits per bonus point, the
# band the original four goods already sat in); standing gates match
# TIERS thresholds.
STOCK = {'Repair kit': (250, 0), 'Secure communicator': (600, 5),
         'Engineering toolkit': (1200, 30),
         'Armored civilian clothing': (1800, 55),
         'Comlink': (150, 0), 'Flight jacket': (200, 0),
         'Utility Belt': (250, 0), 'Padded Work Vest': (300, 0),
         'Reinforced Work Gloves': (220, 0), 'Stun Pistol': (400, 5),
         'Vibro-Dagger': (380, 5), 'Concealed blaster': (650, 5),
         'Encrypted datapad': (700, 15),
         'Energy Shield Generator': (950, 15),
         'Blaster pistol': (1100, 15), 'Bounty Hunter Helmet': (1500, 30)}
EXCLUSIVE = {v[0]: key for key, v in SIGNATURES.items()}
STOCK.update({name: (2000, 30) for name in EXCLUSIVE})
for _name, _spec in KIT.items():
    STOCK[_name] = _spec[-2:]
    EXCLUSIVE[_name] = _spec[0]
for _faction, _items in CATALOG.items():
    for _name, _slot, _effect, _bonus, _price, _minimum in _items:
        STOCK[_name] = (_price, _minimum)
        EXCLUSIVE[_name] = _faction
TERMS = {'routine': (5, 10), 'sensitive': (10, 20), 'critical': (15, 30)}
GATES = {'E': 2, 'D': 2, 'C': 3, 'B': 3, 'A': 4, 'S': 5, 'EX': 5}


def tier(rep):
    return next((name, rate) for minimum, name, rate in TIERS if rep >= minimum)


def seed(records):
    pc = records['character']
    # Migrate explicit balances only. A uniform, title or rumor cannot establish membership.
    origin = {}
    for key, rep in pc.get('faction_standing', {}).items():
        require(key in NAMES and type(rep) is int and -100 <= rep <= 100, 'Review legacy standing')
        origin[key] = dict(rep=rep, ip=0)
    return dict(schema=1, owner=pc['id'], origin=origin, balances=copy.deepcopy(origin), receipts=[])


def visible(row):
    return (row.get('hidden') is not True and row.get('known') is not False
            and row.get('private') is not True and row.get('visibility','public') in ('public','player'))


def public(records):
    ledger = records.get('factions') or seed(records)
    return [dict(name=NAMES[key], standing=row['rep'], influence=row['ip'],
                 tier=tier(row['rep'])[0], reward_percent=tier(row['rep'])[1])
            for key, row in sorted(ledger['balances'].items())]


def adjustment(accounts, key, rep, ip):
    require(key in NAMES, 'Unknown faction')
    row = accounts.setdefault(key, dict(rep=0, ip=0))
    require(row['ip'] + ip >= 0, 'Insufficient influence')
    rep = min(100, max(-100, row['rep'] + rep)) - row['rep']
    row['rep'] += rep
    row['ip'] += ip
    return dict(faction=key, standing=rep, influence=ip, tier=tier(row['rep'])[0])


def contract(terms):
    require(isinstance(terms, dict) and set(terms) in (
        {'sponsor','risk','fee'}, {'sponsor','risk','fee','opponent'}), 'Incomplete faction contract')
    key = terms['sponsor']
    require(key in NAMES and terms['risk'] in TERMS and type(terms['fee']) is int
            and 0 <= terms['fee'] <= 1000000, 'Invalid contract terms')
    if 'opponent' in terms:
        require(terms['opponent'] in NAMES and terms['opponent'] != key, 'Invalid public opponent')
    return key


def settle(accounts, source):
    """Pure receipt replay. All money and influence are calculated here."""
    kind, key = source['kind'], source['faction']
    require(key in NAMES, 'Unknown faction')
    rep = accounts.get(key, {}).get('rep', 0)
    _, bonus = tier(rep)
    effects = []
    credits = 0
    if kind in ('mission', 'gate', 'betrayal'):
        terms = source['terms']
        require(contract(terms) == key, 'Wrong sponsor')
        gain, ip = TERMS[terms['risk']]
        if kind == 'betrayal':
            gain, ip = -10 - 2 * gain, 0
        else:
            credits = terms['fee'] * (100 + bonus) // 100
            if kind == 'gate':
                require(source['rank'] in GATES, 'Invalid Gate rank')
                gain = GATES[source['rank']]
                ip = 2 * gain
        effects.append(adjustment(accounts, key, gain, ip))
        if 'opponent' in terms:
            effects.append(adjustment(accounts, terms['opponent'], 3 if kind == 'betrayal' else -2, 0))
    elif kind=='relief':
        from regions import METHODS, STAGES, payout
        require(source['method'] in METHODS and source['base'] in [s[3] for s in STAGES if s[3]]
                and rep>=-9, 'Invalid faction offer')
        credits=payout(source['base'],source['method'],bonus)
        effects.append(adjustment(accounts,key,3,5))
    elif kind in ('buy','favor'):
        # Normalize only during receipt replay. Never sell a legacy alias.
        source = dict(source, item=issue_name(source['item']))
        require(source['item'] in STOCK, 'Unknown requisition')
        require(EXCLUSIVE.get(source['item'], key) == key, 'Item belongs to another desk')
        if source['item'] in KIT:
            require(local(source.get('port')), 'Corellia yard issue only')
        price, minimum = STOCK[source['item']]
        require(rep >= minimum, 'Standing too low for this item')
        if 'market' in source:
            rate=source['market']['markup']
            require(rate in (25,50),'Invalid surcharge')
            price=price*(100+rate)//100
        credits = -(price * (100 - bonus) // 100)
        if kind == 'favor':
            credits = -((-credits + 1) // 2)
        effects.append(adjustment(accounts, key, 0, -20 if kind == 'favor' else 0))
    elif kind == 'audience':
        require(rep >= 5, 'An introduction requires positive standing')
        effects.append(adjustment(accounts, key, 0, -10))
    else:
        raise ValueError('Unsupported faction operation')
    return dict(credits=credits, effects=effects)


def validate(ledger, pc):
    require(isinstance(ledger, dict) and ledger.get('schema') == 1 and ledger.get('owner') == pc['id']
            and isinstance(ledger.get('receipts'), list) and isinstance(ledger.get('balances'), dict)
            and isinstance(ledger.get('origin'), dict), 'Invalid faction ledger')
    accounts = copy.deepcopy(ledger['origin'])
    for key, row in accounts.items():
        require(key in NAMES and type(row['rep']) is int and -100 <= row['rep'] <= 100
                and row['ip'] == 0, 'Invalid faction opening balance')
    used = set()
    for entry in ledger['receipts']:
        key = entry['key']
        require(isinstance(key, str) and key and key not in used and entry['action'], 'Repeated settlement')
        used.add(key)
        require(settle(accounts, entry['source']) == entry['result'], 'Faction receipt mismatch')
    require(accounts == ledger['balances'], 'Faction balance mismatch')
    for row in accounts.values():
        require(type(row['rep']) is int and type(row['ip']) is int, 'Use whole faction balances')


def exchange(r, before, action, op):
    require(isinstance(op, dict) and op.get('op') in ('buy','favor','audience'), 'Invalid exchange')
    kind = op['op']
    key = op.get('faction')
    require(set(op) == ({'op','faction'} if kind == 'audience' else {'op','faction','item'}),
            'Invalid requisition fields')
    scene = before['context_pack']
    require(key in NAMES and key in scene.get('faction_offices', [])
            and scene['loc'] == r['context_pack']['loc'], 'No confirmed local desk')
    require(before['character']['alive'] and not scene.get('pending_action')
            and not before.get('progression', {}).get('combat')
            and not before['gate_run'].get('active') and not r['gate_run'].get('active'),
            'Finish the current encounter first')
    for field in ('character','inventory','missions'):
        require(before[field] == r[field], 'Do not pre-edit exchange records')
    source = dict(kind=kind, faction=key)
    if kind == 'audience':
        missions = r['missions']['records']
        mid = 'audience:' + key
        require(not any(m.get('id') == mid for m in missions), 'Introduction already requested')
        missions.append(dict(id=mid, status='active', title='Await a reply from '+NAMES[key],
                             kind='introduction', requested_at=scene['loc']))
    else:
        item = op['item']
        items = r['inventory']['items']
        require(item in STOCK and item not in map(issue_name, owned(r['inventory'])), 'Unavailable or already owned')
        if item in KIT:
            require(local(scene['loc']), 'Corellia yard issue only')
            source['port'] = scene['loc']
        from regions import price_stamp
        stamp=price_stamp(before,item)
        if stamp:
            source.update(market=stamp,port=scene['loc'])
        source['item'] = item
        items.append(item)
    return 'exchange:' + action, source


def transitions(before, r, awards):
    """An existing public offer must survive unchanged through its settlement."""
    groups = [('mission', before['missions']['records'], r['missions']['records']),
              ('gate', [before['gate_run']], [r['gate_run']])]
    for kind, old_rows, rows in groups:
        for old in old_rows:
            if 'faction_contract' not in old:
                continue
            active = old.get('active') if kind == 'gate' else old.get('status') == 'active'
            if not active:
                continue
            terms = old['faction_contract']
            sponsor = contract(terms)
            mid = old.get('id')
            matches = [row for row in rows if row.get('id') == mid]
            require(mid and len(matches) == 1 and matches[0].get('faction_contract') == terms,
                    'Keep the signed contract until settlement')
            row = matches[0]
            require(visible(old) and visible(row), 'Use only publicly acknowledged contracts')
            objective = kind + ':' + str(mid)
            breached = kind == 'mission' and row.get('status') == 'betrayed'
            done = row.get('status') == ('cleared' if kind == 'gate' else 'completed')
            if not (done or breached):
                continue
            require(breached or objective in awards, 'Settle with the corresponding progression award')
            source = dict(kind='betrayal' if breached else kind, faction=sponsor, terms=terms)
            if kind == 'gate':
                source['rank'] = old['rank']
            yield objective, source


def run(r, before, action, proposal):
    ledger = copy.deepcopy(before.get('factions') or seed(before))
    r['factions'] = ledger
    for row in [*r['missions']['records'], r['gate_run']]:
        if 'faction_contract' in row:
            contract(row['faction_contract'])
            require(visible(row), 'Private contracts cannot issue public standing')
    offices = r['context_pack'].get('faction_offices', [])
    require(isinstance(offices, list) and all(k in NAMES for k in offices), 'Invalid local desks')
    awards = {v['key'] for v in r['progression']['xp_history'] if v['action'] == action}
    pending = list(transitions(before, r, awards))
    if 'faction_exchange' in proposal:
        require(not pending and not proposal.get('progression_updates'), 'Exchange needs a separate turn')
        pending.append(exchange(r, before, action, proposal['faction_exchange']))
    from regions import apply, refresh
    if 'supply' in proposal:
        require(not pending,'Separate relief and desk operations')
        outcome=apply(r,proposal['supply'],action)
        if outcome:
            r['history']['events'][-1]['faction_results']=[outcome]
    if not pending:
        refresh(r)
        return
    pc = r['character']
    require(pc['alive'] and pc['credits'] == before['character']['credits']
            and not before['context_pack'].get('pending_action'), 'Do not prepay a faction outcome')
    for key, source in pending:
        result = settle(ledger['balances'], source)
        pc['credits'] += result['credits']
        require(pc['credits'] >= 0, 'Insufficient credits')
        ledger['receipts'].append(dict(action=action, key=key, source=source, result=result))
    refresh(r)
    r['history']['events'][-1]['faction_results'] = [v['result'] for v in ledger['receipts'][-len(pending):]]



def desk_view(records):
    """Read-only quotes. No introduction, purchase or call is committed by inspecting them."""
    ledger = records.get('factions') or seed(records)
    desks = []
    for key in records['context_pack'].get('faction_offices', []):
        row = ledger['balances'].get(key, dict(rep=0, ip=0))
        offers = []
        for item, (_, minimum) in STOCK.items():
            if item in KIT and not local(records['context_pack']['loc']):
                continue
            if EXCLUSIVE.get(item, key) != key or row['rep'] < minimum or item in map(issue_name, owned(records['inventory'])):
                continue
            for kind in ('buy','favor'):
                if kind == 'favor' and row['ip'] < 20:
                    continue
                from regions import price_stamp
                quote=dict(kind=kind,faction=key,item=item,port=records['context_pack']['loc'])
                stamp=price_stamp(records,item)
                if stamp:
                    quote['market']=stamp
                cost=-settle(copy.deepcopy(ledger['balances']),quote)['credits']
                offers.append(dict(item=item, op=kind, credits=cost, ip=20 if kind == 'favor' else 0,
                                   affordable=cost <= records['character']['credits']))
        requested = any(m.get('id') == 'audience:'+key for m in records['missions']['records'])
        desks.append(dict(id=key, name=NAMES[key], offers=offers, audience_available=(
            not requested and row['rep'] >= 5 and row['ip'] >= 10)))
    return dict(standing=public(records), desks=desks)


if __name__ == '__main__':
    import argparse
    from campaign_save import load
    parser = argparse.ArgumentParser()
    parser.add_argument('--save', type=Path, required=True)
    print(json.dumps(desk_view(load(parser.parse_args().save)['records']), indent=2))
