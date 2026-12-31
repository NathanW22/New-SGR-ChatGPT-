"""Build the Ninth Berth negotiation using actual save transactions in a disposable directory."""
import copy
import json
from pathlib import Path
import tempfile

from campaign_save import atomic, commit, envelope, load
from demo_campaign import create
from factions import NAMES, seed, public

ROOT = Path(__file__).resolve().parents[1]
ROUTES = [
    ('WAYF','MERG',700,'sensitive', 'Run the relief launch',
     'Give the berth to the clinic ship. The Guild loses its bonded cargo slot.',
     'A surgeon in a yellow apron catches the line. Twenty cots roll through the customs hall before the first invoice prints.'),
    ('MERG','WAYF',1300,'critical','Honor the freight bond',
     'Bring the oxygen tanks through first. The clinic will have to dock across the flats.',
     'The gauges in the lower district climb out of the red. Across the flats, orderlies unload patients into a driving rain.'),
    ('AEGI','CRIM',850,'critical','Open the customs net',
     'Use the empty slip as bait for a ship running stolen transponders.',
     'A tug glides into the net flying your own registration. The inspector folds the duplicate transponder into an evidence bag.'),
    ('CRIM','AEGI',1600,'sensitive','Let the tug go dark',
     'Sell ninety seconds of silence to a captain carrying a sealed passenger list.',
     'Nobody speaks until the tug clears the breakwater. Your receiver lights up with the names of six people declared dead last winter.'),
    ('VAGA','CORP',900,'sensitive','Float the repair yard',
     'Tie up a damaged work platform before the corporate salvage team can claim it.',
     'The foreman cuts the auction tag off the crane. A shift whistle sounds for the first time in three months.'),
    ('SHBR','REDR',1150,'critical','Sell the original log',
     'Give the Brokers proof someone booked the same berth under six names.',
     'The broker reads the last signature twice. “This one signed tomorrow.” She slides a second copy back across the counter.'),
]


def proposal(snapshot, action, text):
    records = copy.deepcopy({k:snapshot['records'][k] for k in ('clock_state','context_pack','history')})
    for key in ('clock_state','context_pack'):
        records[key]['turn'] += 1
    records['history']['events'].append(dict(action_id=action, event=text))
    records['context_pack']['prose'] = text
    return dict(action_id=action, expected_revision=snapshot['revision'], records=records)


def branch(root, route):
    key, opponent, fee, risk, title, hook, outcome = route
    create(root)
    r = load(root)['records']
    r['world_sim']['threads'] = {}
    r['world_sim']['activities'] = {}
    r['inventory']['items'] = ['Comlink','Flight jacket']
    r['character'].update(credits=450, faction_standing={key:10})
    r['factions'] = seed(r)
    r['context_pack'].update(loc='Berth Nine', faction_offices=[key])
    terms = dict(sponsor=key,opponent=opponent,fee=fee,risk=risk)
    r['missions']['records'] = [dict(id='berth',status='active',kind='faction',faction_contract=terms)]
    atomic(root/'campaign_state.json', envelope(r,0,{}))
    offer = proposal(load(root), 'deliver', outcome)
    offer['records']['missions'] = copy.deepcopy(r['missions'])
    offer['records']['missions']['records'][0]['status'] = 'completed'
    offer['progression_updates'] = [dict(op='mission',id='berth')]
    settled = commit(root,offer)
    current = settled['records']
    next_moves = []
    for name, verb, item, ending in [
        ('Ask for a private audience','audience',None,'A clerk stamps your request. The time and place are still blank.'),
        ('Buy a secure communicator','buy','Secure communicator','The clerk seals a new handset in a foil sleeve. You pocket it, still switched off.'),
        ('Call in a favor for the handset','favor','Secure communicator','The clerk tears up half the invoice. “Next time, we’re square.”'),
        ('Buy a repair kit','buy','Repair kit','A compact tool roll slides across the counter. The last socket still smells of hot steel.'),
        ('Trade influence for a cheaper kit','favor','Repair kit','A mechanic signs the discount in grease pencil and hands you a fresh kit.'),
        ('Leave the desk','leave',None,'You count the credits once and take the long way back to the ship.')]:
        plan = proposal(settled, 'desk', ending)
        if verb != 'leave':
            plan['faction_exchange'] = dict(op=verb, faction=key)
            if item:
                plan['faction_exchange']['item'] = item
        after = commit(root, plan, preview=True)['records']
        def ip(data):
            return data['factions']['balances'][key]['ip']
        next_moves.append(dict(name=name, ending=ending, credits=after['character']['credits'],
                               ip=ip(after), cost=current['character']['credits']-after['character']['credits'],
                               spent=ip(current)-ip(after)))
    return dict(sponsor=NAMES[key], opponent=NAMES[opponent], title=title, fee=fee, hook=hook, outcome=outcome,
                rows=public(current), moves=next_moves, credits=current['character']['credits'],
                resolution=current['history']['events'][-1]['resolution'])


def build():
    with tempfile.TemporaryDirectory() as tmp:
        routes = [branch(Path(tmp)/row[0], row) for row in ROUTES]
    template = (ROOT/'tools/preview/ninth-berth.html').read_text(encoding='utf8')
    (ROOT/'docs/SGR-Ninth-Berth.html').write_text(
        template.replace('/*ROUTES*/',json.dumps(routes,ensure_ascii=False).replace('<',r'\u003c')), encoding='utf8')


if __name__ == '__main__':
    build()

# SGR ASSET SKILL 1
# ninth-berth-1230@e098df6e1c5a84a591b5f26338e236c4487a1d16a359ff1148dfd9482c6df1ef
# Output SHA-256 eb63224f5e5e0587ca6dd094f811e3edfedbbc1f446e906c3f01199afa4cfe94
# Tool Dart 3.14.4 and Python 3
# Source status source
# How Run python3 tools/ninth_berth.py. Each route signs a public contract, commits it and previews six follow-ups in isolation.
# Use field-trial-1230@20b675c93ad6fbae722d05a5466fe14a453caa65bd6cc1cac2211f45b8e4bc67 [layout] Reuse six choices and the custom narrator handoff.
# Use faction-list-1230@9678f1459a795dbca16faca37262cf6b32eb33caa9e14f2ad4052d56dda4ffd9 [data] Resolve both signatories by NPC compiler ID.
# Provides [layout] Compact offline decision deck.
# Provides [mechanics] Faction ledger settlement and desk transactions.
# Provides [story] Six rival berth claims and their consequences.
# See stamp.json for settings, input order and exact source hashes.
