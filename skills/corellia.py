"""SGR roster-1121. Apply four reviewed decisions to the immutable roster-1120."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SOURCE, = (ROOT / 'assets/workshop/roster-1120').glob('*/output/seed.json')
ARC = {'ARC-SV': 'Human', 'ARC-ZV': 'Precursor-human hybrid', 'ARC-DV': 'Sith Pureblood'}
RESIDENTS = [
    ('REPU034','Idra Tann','Human','Port appropriations clerk',
     'Counts in shifts, even when she talks about her children.',
     'Keeps the rescue fund ledger in duplicate. Wants her brother on the night tug paid.'),
    ('VAGA034','Bex Rill','Duros','Test pilot and Nine Pylons challenger',
     'Calls every turn like a race marshal. Goes quiet before a lie.',
     'Races to buy a berth for grounded pilots. Knows which pylon camera lags.'),
    ('CORP006','Tal Oris','Zabrak','Dry dock warranty engineer',
     'Answers with a tolerance, then translates it for the room.',
     'Signed the first fleet recall. Will sacrifice a promotion to prevent the second.'),
    ('BLAC034','Nima Pell','Twi’lek','Night shift freight broker',
     'Never uses a surname on an open channel.',
     'Trades access for protection. Her ledger doubles as a list of families she feeds.'),
    ('CORP007','Evin Marr','Human','Reserve fuel lease counsel',
     'Repeats the question exactly before choosing which word to dispute.',
     'Can keep the tug fleet fueled for one more shift. The sealed bid bears his initials.'),
    ('CRIM034','Rusk Vale','Human','Scrap auctioneer and data fence',
     'Starts each offer with a true detail about the last buyer.',
     'Buys scrapped memory cores for blackmail. A former apprentice still has his signing die.'),
]


def build():
    data = json.loads(SOURCE.read_bytes())
    # Preserve PR 15's reviewed changes by stable ID. Never renumber an inmate.
    accord = json.loads((ROOT/'skills/accord_roster.json').read_bytes())
    for table, key in [('npcs', 'npc_id'), ('locations', 'location_id')]:
        rows = {r[key]:r for r in data[table]}
        rows.update({r[key]:r for r in accord[table]})
        data[table] = list(rows.values())
    by_id = {r['npc_id']: r for r in data['npcs']}
    for key, species in ARC.items():
        if by_id[key]['species']:
            raise ValueError('Review existing ARC species')
        by_id[key]['species'] = species
    data['locations'].append(dict(location_id='LOC034', name='Corellia', type='Planet',
        key_lore_notes='Coronet’s shipyards cut their night shifts by the sound of the Nine Pylons race. The Port Assembly controls reserve fuel leases, the guild crews the rescue tugs and two rival syndicates trade stolen berth records. A sealed appropriation can strand a fleet. Follow the shift stamps before trusting a public roll call.'))
    for key, name, species, role, voice, traits in RESIDENTS:
        data['npcs'].append(dict(npc_id=key, name=name, species=species, role=role,
                                loc_id='LOC034', faction_id=key[:4],
                                dialogue_voice=voice, key_traits=traits))
    return json.dumps(data, indent=2, ensure_ascii=False).encode() + b'\n'


if __name__ == '__main__':
    if sys.argv[1:] == ['--verify']:
        if build() != (ROOT/'assets/seed.json').read_bytes():
            raise ValueError('Roster drift')
    elif len(sys.argv)==1:
        sys.stdout.buffer.write(build())
    else:
        raise SystemExit('Use --verify or redirect stdout to assets/seed.json')
