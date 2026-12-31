"""Per-listener attribution. Facts stay in the social ledger, never in narrator prose."""
from collections import defaultdict
import re

from campaign_save import digest, require
from world_sim import active

# Mechanical vocabulary. Text supplied by a host cannot smuggle in a name or motive.
DEEDS = ('rescue', 'mercy', 'brutality', 'intimidation', 'prowess')
IDENTITIES = ('recognized', 'suspected', 'masked', 'excluded')
KINDS = ('account', 'retract')
SHAPES = {'account': 'case deed identity witness share', 'retract': 'origin witness share'}


def description(row):
    if row['kind'] == 'retract':
        return 'The original witness withdrew the account.'
    return f"{row['deed'].capitalize()} · " + {
        'recognized': 'the witness identifies the player.',
        'suspected': 'the witness suspects the player.',
        'masked': 'identity unknown.',
        'excluded': 'the witness believes it was someone else.',
    }[row['identity']]


def valid_account(row):
    return (isinstance(row.get('case'), str)
            and re.fullmatch('[A-Za-z0-9][A-Za-z0-9_.-]{0,63}', row['case'])
            and row.get('deed') in DEEDS and row.get('identity') in IDENTITIES)


def record(state, people, pc, op, turn, action, now):
    from consequences import _spread
    from social import add, remember
    key, who, kind = op['id'], op['witness'], op['op']
    require(now is not None and isinstance(who, str) and who != pc
            and active(people.get(who)) and people[who].get('available') is not False
            and type(op['share']) is bool, 'Confirm an available NPC witness and sharing decision')
    if kind == 'account':
        require(valid_account(op), 'Invalid account, identity or deed')
        fields = {k: op[k] for k in ('case', 'deed', 'identity')}
    else:
        source = op['origin']
        root = state['events'].get(source) if isinstance(source, str) else None
        require(root and root['kind'] == 'account' and root['witnesses'] == [who]
                and root['turn'] < turn,
                'Only the original witness can retract an earlier identification')
        fields = dict(origin=source)
    code = 'ACCOUNT_' + digest(key)[:24].upper()
    add(state, key, kind, action, turn, minute=now, witnesses=[who], code=code,
        text=description(dict(kind=kind, **fields)), share=op['share'], **fields)
    remember(state, who, code, key, react=False)
    if op['share']:
        _spread(state, people, key, who, key, now, 0, action, turn)


def structured(state, key):
    event = state['events'].get(key, {})
    return state['events'].get(event.get('root', key), {}).get('kind') in KINDS


def _validate_sources(state):
    events = state['events']
    seen, deeds, withdrawn = set(), {}, set()
    for key, e in events.items():
        if e['kind'] not in KINDS:
            continue
        witnesses = e.get('witnesses')
        require(isinstance(witnesses, list) and len(witnesses) == 1
                and isinstance(witnesses[0], str) and witnesses[0] in state['actors']
                and type(e.get('share')) is bool and type(e.get('minute')) is int
                and e.get('code') == 'ACCOUNT_' + digest(key)[:24].upper(),
                'Invalid account source')
        if e['kind'] == 'account':
            require(valid_account(e), 'Invalid account, identity or deed')
            pair = (e['case'], witnesses[0])
            require(pair not in seen and deeds.setdefault(e['case'], e['deed']) == e['deed'],
                    'One act per case and one original account per witness')
            seen.add(pair)
        else:
            ref = e.get('origin')
            root = events.get(ref) if isinstance(ref, str) else None
            require(root and root['kind'] == 'account' and root['witnesses'] == witnesses
                    and root['turn'] < e['turn']
                    and ref not in withdrawn, 'Invalid or duplicate correction')
            withdrawn.add(ref)
        require(e['text'] == description(e), 'Changed account wording')


def _validate_delivery(state):
    events = state['events']
    for key, m in state['reports'].items():
        sent = events[key]
        memory = sent.get('memory')
        root = m.get('root')
        if not (structured(state, memory) or events.get(root, {}).get('kind') in KINDS):
            continue
        src = events.get(memory, {})
        origin = events.get(root, {})
        require(origin.get('kind') in KINDS and src.get('root', memory) == root
                and (memory == root or src.get('kind') == 'receipt' and src.get('status') == 'delivered')
                and src.get('witnesses') == [m['sender']] and src['turn'] <= sent['turn']
                and sent['sender'] == m['sender'] and sent['recipient'] == m['recipient']
                and m['text'] == origin['text'] and m['code'] == src['code']
                and (not m.get('automatic') or origin['share']), 'Invalid account route')
        if m['status'] in ('delivered', 'failed'):
            e = events.get(m.get('receipt'), {})
            require(e.get('kind') == 'receipt' and e.get('report') == key
                    and e['status'] == m['status'] and e['turn'] >= sent['turn']
                    and (m.get('automatic') or sent['turn'] < e['turn'])
                    and (m['status'] == 'delivered' or not e.get('witnesses')),
                    'Missing account delivery evidence')
    for key, e in events.items():
        if e['kind'] != 'receipt':
            continue
        msg = state['reports'].get(e.get('report'), {})
        if not (structured(state, key) or structured(state, msg.get('root'))):
            continue
        require(msg.get('receipt') == key and e['status'] == msg['status']
                and (e['status'] == 'failed' and 'root' not in e or
                     e['status'] == 'delivered' and e.get('root') == msg['root']
                     and e.get('witnesses') == [msg['recipient']]
                     and type(e.get('credible')) is bool
                     and e.get('sender') == msg['sender'] and e.get('text') == msg['text']),
                'Unverified account receipt')


def _case(rows):
    # Each row is a distinct original witness. Multiple senders never count twice.
    live = [r for r in rows if not r['withdrawn']]
    usable = [r for r in live if r['trusted']]
    positive = [r for r in usable if r['identity'] == 'recognized']
    negative = any(r['identity'] == 'excluded' for r in usable)
    direct = any(r['direct'] for r in positive)
    if not live:
        band = 'withdrawn'
    elif not usable:
        band = 'distrusted'
    elif negative and any(r['identity'] != 'excluded' for r in usable):
        band = 'conflicting'
    elif negative:
        band = 'challenged'
    elif direct:
        band = 'witnessed'
    elif len(positive) >= 2:
        band = 'corroborated'
    elif positive:
        band = 'reported'
    else:
        band = 'suspected'
    return dict(deed=rows[0]['deed'], basis=band,
                learned=max(row['turn'] for row in rows))


def _stance(row):
    band, deed = row['basis'], row['deed']
    if band in ('withdrawn', 'challenged'):
        return 'withhold judgment'
    if band in ('distrusted', 'conflicting', 'suspected'):
        return 'verify identity'
    firm = band in ('witnessed', 'corroborated')
    if deed in ('brutality', 'intimidation'):
        return 'afraid' if firm else 'wary'
    if deed == 'prowess':
        return 'respectful' if firm else 'curious'
    return 'reassured' if firm else 'hopeful'


def resolve(state):
    """Fold the ledger once per transition, independent of actor count and JSON order."""
    events = state['events']
    sources = {k: e for k, e in events.items() if e['kind'] in KINDS}
    if not sources:
        return {}
    # Earlier saves have explicit direct rescue observations. Never infer one from free text.
    rescues = {}
    heard = defaultdict(dict)
    for key, e in events.items():
        if e['kind'] == 'observe' and e.get('code') == 'PC_SAVED_ME':
            for witness in e['witnesses']:
                rescues[witness] = min(rescues.get(witness, e['turn']), e['turn'])
        direct = key in sources
        ref = key if direct else e.get('root')
        if not direct and (e['kind'] != 'receipt' or e.get('status') != 'delivered' or ref not in sources):
            continue
        who = e['witnesses'][0]
        trust = direct or e['credible']
        # Only the first usable delivery can change when a listener learned a fact.
        quality = (direct, trust, -e['turn'])
        if ref not in heard[who] or quality > heard[who][ref]:
            heard[who][ref] = quality
    result = {}
    for who, evidence in heard.items():
        cases = defaultdict(list)
        removed = {sources[k]['origin']: -v[2] for k, v in evidence.items()
                   if sources[k]['kind'] == 'retract'}
        for ref, (direct, trusted, stamp) in evidence.items():
            root = sources[ref]
            if root['kind'] != 'account' or root['identity'] == 'masked':
                continue
            cases[root['case']].append(dict(deed=root['deed'], identity=root['identity'],
                direct=direct, trusted=trusted, withdrawn=ref in removed,
                turn=max(-stamp, removed.get(ref, -1))))
        if not cases:
            continue
        rows = [_case(group) for group in cases.values()]
        rows.sort(key=lambda r: (r['learned'], r['deed'], r['basis']), reverse=True)
        threats = [r for r in rows if _stance(r) == 'afraid']
        focus = threats[0] if threats else rows[0]
        profile = dict(stance=_stance(focus), evidence=focus)
        if threats and (rescues.get(who, focus['learned']) < focus['learned'] or any(r['deed'] in ('rescue', 'mercy') and r['basis']=='witnessed'
                           and r['learned'] < focus['learned'] for r in rows)):
            profile['contrast'] = 'Remembers personal evidence of kindness before the danger.'
        if threats and any(r['deed'] == 'prowess' and r['basis'] in ('witnessed', 'corroborated')
                           for r in rows):
            profile['risk'] = 'Believes the danger is backed by demonstrated power.'
        if focus != rows[0]:
            profile['latest'] = rows[0]
        result[who] = profile
    return result


def refresh(state):
    if any(e['kind'] in KINDS for e in state['events'].values()):
        _validate_sources(state)
        _validate_delivery(state)
        state['impressions'] = resolve(state)


def validate(state):
    if 'impressions' in state or any(e['kind'] in KINDS for e in state['events'].values()):
        try:
            _validate_sources(state)
            _validate_delivery(state)
            require(state.get('impressions') == resolve(state), 'Stale private reputation')
        except (KeyError, TypeError, IndexError, AttributeError) as exc:
            raise ValueError('Invalid account ledger') from exc


def view(state, who):
    require(who in state['actors'], 'Unknown participant')
    return state.get('impressions', {}).get(who, {})



def demo():
    """Exercise a long reunion on an isolated social graph. No campaign writes."""
    from social import advance
    actors = [dict(id=name, name=name, public_contact=dict(
        channel='dock relay', connections=peers)) for name, peers in (
            ('porter', []), ('medic', ['porter', 'relay']), ('relay', ['porter']),
            ('inspector', ['porter']))]
    r = dict(character=dict(id='pilot'), npcs=dict(records=actors))
    state = None
    steps = []

    def run(day, turn, time, label, *updates):
        nonlocal state
        before = r.get('clock_state')
        r['clock_state'] = dict(day=day, turn=turn, local_time=time)
        state = advance(r, state, 'trial-'+str(turn), list(updates), before=before)
        steps.append(dict(day=day, turn=turn, moment=label, impression=view(state, 'porter')))

    def saw(who, deed):
        return dict(id=who, op='account', case=deed, deed=deed, identity='recognized',
                    witness=who, share=who != 'porter')

    run(4, 25, '09:00', 'The porter sees the pilot carry a survivor out.', saw('porter', 'rescue'))
    run(189, 3996, '23:50', 'A medic sends an identification. Nothing has arrived.', saw('medic','brutality'))
    run(189, 3997, '23:55', 'The medic’s account reaches the porter.')
    run(190, 4000, '00:00', 'A second witness files an independent report.', saw('inspector','brutality'))
    run(190, 4001, '00:05', 'The second report arrives as the pilot returns.')
    run(190, 4002, '00:06', 'The inspector withdraws the identification at the source.',
        dict(id='withdraw', op='retract', origin='inspector', witness='inspector', share=True))
    run(190, 4003, '00:11', 'The correction reaches the porter. One allegation remains.')
    return dict(exercise='The porter at the lift', steps=steps)
