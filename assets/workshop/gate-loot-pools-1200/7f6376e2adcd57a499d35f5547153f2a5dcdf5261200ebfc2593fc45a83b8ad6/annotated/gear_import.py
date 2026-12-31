#!/usr/bin/env python3
"""Sheet compiler for the imported gear tables and conversion fixtures.

Provenance refresh (2026-12-30, base main 5604e5b / 1.11.0): this is the
original sheet compiler whose absence docs/gear-import.md recorded for
PR #1, brought into the repo with its pinned input so the registry and
loot pools are reproducible instead of preserved on trust.

Inputs (pinned revisions, per skills/README.md draft flow):
  test/fixtures/sheet_export.json        verbatim export of the canonical
                                          sheets (clean10 gear fill,
                                          2026-12-30; Abilities schema v2
                                          95 rows, Sith Artifacts retained
                                          at the 5-sample pin pending the
                                          parallel provenance-schema batch)
  test/fixtures/sheet_export.stamp.json  input revision + sha256 + counts

Outputs:
  assets/gear_registry.json    396 entries from 399 Weapons/Armor/
                               Accessories rows (3 duplicate generics
                               dropped, recorded in meta; Nathan's call)
  assets/gate_loot_pools.json  rank x role weighted pools, named items
                               excluded (hand-placed loot)
  test/fixtures/consumables.json        67 rows, effect-token normalized
  test/fixtures/crafting.json           469 recipes (334 gear subset)
  test/fixtures/materials_loc_join.json 33 materials vs sites/LOCs
  test/fixtures/relic_traits.json       27 site relics, flavour only

The fixtures are provisional data in test fixtures until receiving code
exists (docs/parallel-development.md): no use/craft/relic system reads
them, they are not bundled in pubspec.yaml, and a draft run never
changes a live inventory, registry or loot pool. Only a reviewed data
refresh PR replaces the live tables. Mods/enhancements/currency are
explicitly excluded from conversion: they need per-instance socket
identity, which name-keyed PC items do not have yet. Relic label and
corruption fields are likewise excluded pending Nathan's provenance
call; corruption is assigned by provenance, never as a template stat.

Usage:
  python3 -B tools/gear_import.py           regenerate all outputs
  python3 -B tools/gear_import.py --check   fail if outputs drift
"""
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INPUT = ROOT / 'test/fixtures/sheet_export.json'
STAMP = ROOT / 'test/fixtures/sheet_export.stamp.json'
GENERATOR = 'tools/gear_import.py'
GENERATOR_VERSION = 1
GAME = 'Star Gate Runner 1.20.0'

TIERS = ['E', 'D', 'C', 'B', 'A', 'S']
# Tier -> flat bonus, calibrated to in-game anchors: generic Lightsaber
# +6 (= B), Blaster pistol +4 (= C), crate Legendary +15 (= named S).
BONUS_LADDER = {'E': 2, 'D': 3, 'C': 4, 'B': 6, 'A': 9, 'S': 12}
NAMED_BONUS_BUMP = 3
GRADE = {'E': 'Worn', 'D': 'Serviceable', 'C': 'Reinforced',
         'B': 'Precision', 'A': 'Masterwork', 'S': 'Ascendant'}
RARITY_TAGS = ['legendary', 'rare', 'uncommon', 'common']
RARITY_FALLBACK = {'E': 'common', 'D': 'common', 'C': 'uncommon',
                   'B': 'rare', 'A': 'rare', 'S': 'rare'}
SLOT_MAP = {
    'either_hand': 'main', 'two_handed': 'main', 'off_hand': 'off',
    'chest': 'chest', 'body': 'chest', 'shoulders': 'chest',
    'head': 'head', 'legs': 'legs', 'feet': 'feet', 'back': 'back',
    'hands': 'utility', 'waist': 'utility',
}
# Duplicate names: the registry is name-keyed, so each pair keeps the
# more complete entry. Dropped IDs stay dropped until Nathan merges or
# renames them in the sheets; do not silently change this set.
DROP_IDS = {'WPN-2001', 'WPN-3001', 'WPN-3002'}  # Vibroblade, DH-17, E-11

FORCE_BUFFS = {'force_synergy', 'focus', 'meditation', 'wisdom_aura',
               'living_force', 'force_sight', 'battle_focus', 'resolve',
               'dark_synergy', 'ichor_synergy', 'passion',
               'balance_synergy', 'hunger_aura', 'pain_aura'}
SOCIAL_BUFFS = {'authority_aura', 'diplomacy', 'diplomacy_aura', 'charm',
                'streetwise', 'anonymity', 'fear', 'fear_aura',
                'intimidate', 'luck', 'stealth'}
ENG_BUFFS = {'utility', 'scavenge', 'scavenger_synergy', 'scrapper',
             'pilot', 'farmer', 'smuggle'}
DUEL_BUFFS = {'dueling', 'brutal'}
ARMOR_BUFFS = {'tough', 'desert_synergy', 'jungle_synergy', 'vacuum_seal',
               'comfort', 'guard'}
AIM_ARMOR_BUFFS = {'visor', 'hud', 'tracking', 'scout', 'perception'}

RANKS = ['E', 'D', 'C', 'B', 'A', 'S', 'EX']
# S/EX reach one band lower: generic A/S armor and accessories barely
# exist once named items are excluded, so a strict band empties the
# Anchor/Guardian pools. EX is distinguished by rare-rarity only.
BANDS = {'E': ['E'], 'D': ['E', 'D'], 'C': ['E', 'D', 'C'],
         'B': ['C', 'B'], 'A': ['B', 'A'], 'S': ['B', 'A', 'S'],
         'EX': ['B', 'A', 'S']}
ROLES = ['Anchor', 'Hunter', 'Control', 'Elite', 'Guardian']
CONTROL_BUFFS = {'stun', 'nonlethal', 'ion', 'grapple', 'suppression'}


def load_sheets(path=INPUT):
    doc = json.loads(Path(path).read_text(encoding='utf-8'))
    return {name: [dict(zip(hdr, row)) for row in rows]
            for name, _tab, hdr, rows in doc['sheets']}


def input_stamp():
    stamp = json.loads(STAMP.read_text(encoding='utf-8'))
    digest = hashlib.sha256(INPUT.read_bytes()).hexdigest()
    if digest != stamp['sha256']:
        raise SystemExit(
            f'sheet export sha256 {digest} != stamp {stamp["sha256"]}; '
            'create a new input revision and update the pin deliberately')
    return stamp


def provenance(sheets):
    stamp = input_stamp()
    return {
        'generator': GENERATOR,
        'generator_version': GENERATOR_VERSION,
        'input': {
            'path': 'test/fixtures/sheet_export.json',
            'revision': stamp['revision'],
            'sha256': stamp['sha256'],
            'sheets': {name: len(rows) for name, rows in sheets.items()},
        },
    }


def buff_stems(raw):
    stems = set()
    for tok in (raw or '').split('|'):
        tok = tok.strip()
        m = re.match(r'[a-z_]+', tok)
        if m and tok != '-':
            stems.add(m.group(0))
    return stems


def effect_for(it):
    stems = buff_stems(it['Buff_Effect_Engine'])
    if it['_sheet'] == 'SGR_Weapons':
        if it['WeaponClass'] == 'Lightsaber':
            return 'saber'
        if it['WeaponClass'] == 'Sniper':
            return 'aim'
        return 'blaster' if it['Category'] == 'ranged' else 'duel'
    if it['_sheet'] == 'SGR_Armor':
        if it['EquipSlot'] == 'head' and stems & AIM_ARMOR_BUFFS:
            return 'aim'
        return 'armor'
    if stems & FORCE_BUFFS:
        return 'force'
    if stems & DUEL_BUFFS:
        return 'duel'
    if stems & ENG_BUFFS:
        return 'engineering'
    if stems & ARMOR_BUFFS:
        return 'armor'
    if stems & SOCIAL_BUFFS:
        return 'social'
    return 'armor' if int(it['Armor'] or 0) >= 1 else 'social'


def build_registry(sheets):
    items = []
    for sheet in ('SGR_Weapons', 'SGR_Armor', 'SGR_Accessories'):
        for row in sheets[sheet]:
            items.append({**row, '_sheet': sheet})
    gear, dropped = {}, []
    for it in items:
        if it['ID'] in DROP_IDS:
            dropped.append(it)
            continue
        tags = [t for t in it['Tags'].split('|') if t]
        named = 'legendary' in tags
        entry = {
            'slot': SLOT_MAP[it['EquipSlot']],
            'effect': effect_for(it),
            'bonus': BONUS_LADDER[it['Tier']]
                     + (NAMED_BONUS_BUMP if named else 0),
            'id': it['ID'],
            'sheet': it['_sheet'],
            'tier': it['Tier'],
            'rarity': next((r for r in RARITY_TAGS if r in tags),
                           RARITY_FALLBACK[it['Tier']]),
            'grade': 'Singular' if named else GRADE[it['Tier']],
            'named': named,
            'category': it['Category'],
            'tags': tags,
            'buff': it['Buff_Effect_Engine'],
            'lore': it['History_Lore'],
            'description': it['Description'],
        }
        if it['_sheet'] == 'SGR_Weapons':
            entry['weapon_class'] = it['WeaponClass']
            entry['damage'] = it['Damage']
            entry['off_eligible'] = it['EquipSlot'] == 'either_hand'
            entry['two_handed'] = it['EquipSlot'] == 'two_handed'
        else:
            entry['armor_value'] = int(it['Armor'] or 0)
        assert it['Name'] not in gear, f"duplicate name: {it['Name']}"
        gear[it['Name']] = entry
    ordered = dict(sorted(gear.items(),
                          key=lambda kv: (TIERS.index(kv[1]['tier']), kv[0])))
    doc = {
        'meta': {
            'table': 'SGR Gear Registry',
            'generated_from': 'sheet_export.json '
                              '(SGR_Weapons/SGR_Armor/SGR_Accessories)',
            'game': GAME,
            **provenance(sheets),
            'shape': 'name -> {slot, effect, bonus, ...}; slot/effect/'
                     'bonus are the engine fields (tools/progression.py '
                     'GEAR), the rest is traceability + narrator context',
            'bonus_ladder': BONUS_LADDER,
            'named_bonus_bump': NAMED_BONUS_BUMP,
            'source_items': len(items),
            'entries': len(ordered),
            'dropped_duplicates': [
                {'id': d['ID'], 'name': d['Name'], 'tier': d['Tier']}
                for d in dropped],
            'dropped_duplicates_note': 'name-keyed registry keeps the '
                'more complete entry per pair; merge/rename in the '
                'sheets is Nathan\'s pending call',
        },
        'gear': ordered,
    }
    return doc


def role_match(role, e):
    wc = e.get('weapon_class', '')
    stems = buff_stems(e['buff'])
    if role == 'Anchor':
        return (e['sheet'] == 'SGR_Armor' or wc in ('Blunt', 'Polearm')
                or (e['sheet'] == 'SGR_Accessories'
                    and e['effect'] == 'armor'))
    if role == 'Hunter':
        return (wc in ('Blaster Rifle', 'Blaster Pistol', 'Sniper')
                or (e['sheet'] == 'SGR_Armor'
                    and e['slot'] in ('head', 'chest')
                    and e['armor_value'] <= 3))
    if role == 'Control':
        return (wc in ('Whip', 'Exotic') or bool(stems & CONTROL_BUFFS)
                or (e['sheet'] == 'SGR_Accessories'
                    and e['effect'] in ('force', 'social', 'engineering')))
    if role == 'Elite':
        # Duel-effect accessories (duelist attire, e.g. CLO-6033 Echani
        # Duelist Silks) are martial-specialist gear like Blade/Vibro
        # weapons; without this clause they matched no role at all and
        # were unreachable in every pool. Guardian stays Force/blade.
        return (wc in ('Polearm', 'Heavy Melee', 'Vibro Weapon', 'Blade',
                       'Unarmed', 'Heavy Weapon')
                or e['category'] == 'shield'
                or (e['sheet'] == 'SGR_Accessories'
                    and e['effect'] == 'duel')
                or (e['sheet'] == 'SGR_Armor' and e['slot'] == 'chest'
                    and e['armor_value'] >= 4))
    if role == 'Guardian':
        return (wc in ('Lightsaber', 'Blade')
                or (e['sheet'] == 'SGR_Accessories'
                    and e['effect'] == 'force')
                or (e['sheet'] == 'SGR_Armor'
                    and e['slot'] in ('chest', 'back')))
    raise ValueError(role)


def weight_for(rank, e):
    rank_tier = 'S' if rank == 'EX' else rank
    dist = TIERS.index(rank_tier) - TIERS.index(e['tier'])
    tier_w = {0: 10, 1: 5, 2: 2}[dist]
    rarity_w = ({'common': 3, 'uncommon': 2, 'rare': 1}
                if rank in ('E', 'D', 'C')
                else {'common': 1, 'uncommon': 2, 'rare': 3})[e['rarity']]
    return tier_w * rarity_w


def build_pools(sheets, gear):
    pools = {}
    for rank in RANKS:
        pools[rank] = {}
        for role in ROLES:
            entries = [{'name': name, 'weight': weight_for(rank, e)}
                       for name, e in gear.items()
                       if not e['named'] and e['tier'] in BANDS[rank]
                       and (rank != 'EX' or e['rarity'] == 'rare')
                       and role_match(role, e)]
            entries.sort(key=lambda x: (-x['weight'], x['name']))
            pools[rank][role] = entries
    return {
        'meta': {
            'table': 'SGR Gate Loot Pools',
            'game': GAME,
            **provenance(sheets),
            'policy': 'E-C gates/enemies: many generic items, broad '
                      'pools. B-S: progressively fewer generics, more '
                      'specialized. Named/legendary items excluded '
                      'from all pools (unique loot, hand-placed).',
            'ranks': RANKS,
            'roles': ROLES,
            'tier_bands': BANDS,
            'weight_rule': 'tier distance (same 10, -1 tier 5, -2 '
                           'tiers 2) x rarity (E-C: common3/uncommon2/'
                           'rare1; B-EX: common1/uncommon2/rare3)',
            'draw': "weighted random by 'weight' within "
                    'pools[rank][role]; every name resolves in '
                    'gear_registry.json',
            'entries': sum(len(v) for r in pools.values()
                           for v in r.values()),
        },
        'pools': pools,
    }


# --- consumable effect-token normalization -------------------------------
# Sheet Effect is free-text dice prose; Duration has 11 spellings. The
# fixture normalizes both to uniform engine tokens and preserves the
# sheet strings verbatim. No use-op semantics are invented: tokens name
# the sheet effect, a future consumer decides how to apply them.
EFFECT_TOKEN_RE = re.compile(
    r'^[a-z_]+(:[a-z0-9_]+)*([+-](\d+d\d+|\d+))?$')


def normalize_effect(raw):
    tokens = []
    for part in raw.split('|'):
        part = part.strip()
        m = re.fullmatch(r'heal (\d+d\d+)', part)
        if m:
            tokens.append(f'heal:{m.group(1)}')
            continue
        m = re.fullmatch(r'repair (\d+d\d+) \(droids\)', part)
        if m:
            tokens.append(f'repair:{m.group(1)}:droids')
            continue
        m = re.fullmatch(r'restore (\d+d\d+) shields', part)
        if m:
            tokens.append(f'restore_shields:{m.group(1)}')
            continue
        m = re.fullmatch(r'(\d+d\d+) (explosive|stun|plasma)', part)
        if m:
            tokens.append(f'damage:{m.group(1)}:{m.group(2)}')
            continue
        m = re.fullmatch(r'(\d+d\d+) ion \(droids', part)
        if m:  # '6d6 ion (droids|shields)' splits across the pipe
            tokens.append(f'damage:{m.group(1)}:ion')
            tokens.append('target:droids')
            continue
        if part == 'shields)':
            tokens.append('target:shields')
            continue
        m = re.fullmatch(r'sateity (\d+) hrs', part)
        if m:  # sheet spelling 'sateity' normalized to satiety
            tokens.append(f'satiety:{m.group(1)}h')
            continue
        if part == 'cure minor poison':
            tokens.append('cure:poison_minor')
            continue
        if part == 'cure all toxins':
            tokens.append('cure:all_toxins')
            continue
        if part.startswith('cure '):
            tokens.append('cure:' + part[5:].replace(' ', '_'))
            continue
        if part in ('disease', 'venom', 'venoms', 'overdose'):
            tokens.append(f'cure:{part}')
            continue
        if part == 'addiction risk':
            tokens.append('addiction_risk')
            continue
        if EFFECT_TOKEN_RE.match(part):
            tokens.append(part)
            continue
        raise ValueError(f'un-normalized consumable effect: {part!r}')
    return tokens


def normalize_duration(raw):
    if raw in ('instant', 'thrown'):
        return raw, None
    m = re.fullmatch(r'(\d+) min', raw)
    if m:
        return f'{m.group(1)}m', int(m.group(1))
    m = re.fullmatch(r'(\d+) hrs?', raw)
    if m:
        return f'{m.group(1)}h', int(m.group(1)) * 60
    raise ValueError(f'un-normalized duration: {raw!r}')


def fixture_meta(sheets, table, note):
    return {'table': table, 'status': 'fixture', 'game': GAME,
            **provenance(sheets), 'note': note}


def build_consumables(sheets):
    rows = []
    for r in sheets['SGR_Consumables']:
        duration, minutes = normalize_duration(r['Duration'])
        rows.append({
            'id': r['ID'], 'name': r['Name'], 'subtype': r['SubType'],
            'tier': r['Tier'],
            'effect_tokens': normalize_effect(r['Effect']),
            'sheet_effect': r['Effect'],
            'duration': duration, 'duration_minutes': minutes,
            'sheet_duration': r['Duration'],
            'potency': int(r['Potency']), 'weight': r['Weight'],
            'tags': [t for t in r['Tags'].split('|') if t],
            'description': r['Description'],
        })
    return {'meta': fixture_meta(
                sheets, 'SGR Consumables conversion fixture',
                'Provisional: no use/consume op exists in the engine. '
                'Effect tokens name the sheet effect only; sheet '
                'strings preserved verbatim for traceability.'),
            'consumables': rows}


GEAR_KINDS = {'Ranged Weapon', 'Melee Weapon', 'Lightsaber', 'Armor',
              'Accessory'}


def build_crafting(sheets):
    rows = []
    for r in sheets['SGR_Crafting']:
        materials = []
        for tok in r['Materials'].split('|'):
            mid, qty = tok.rsplit(':', 1)
            materials.append({'id': mid, 'qty': int(qty)})
        rows.append({
            'recipe_id': r['RecipeID'], 'item_id': r['ItemID'],
            'item_name': r['ItemName'], 'item_kind': r['ItemKind'],
            'gear_subset': r['ItemKind'] in GEAR_KINDS,
            'base_tier': r['BaseTier'], 'materials': materials,
            'sheet_materials': r['Materials'], 'station': r['Station'],
            'tier_rule': r['TierRule'], 'notes': r['Notes'],
        })
    counts = Counter(r['item_kind'] for r in rows)
    return {'meta': fixture_meta(
                sheets, 'SGR Crafting conversion fixture',
                'Provisional: no craft op or station system exists. '
                'Gear subset = Weapon/Armor/Accessory recipes; '
                'Consumable and Mod recipes are carried for '
                'completeness, but mod conversion itself is excluded '
                '(instance identity). Every recipe starts at BaseTier '
                'E; result tier is the lowest material tier consumed.'),
            'counts': {'recipes': len(rows),
                       'gear_subset': sum(r['gear_subset'] for r in rows),
                       'by_kind': dict(sorted(counts.items()))},
            'recipes': rows}


# FoundAt free-text tokens that name a seed location. Everything else
# is listed explicitly: generic source kinds (trade, salvage, ...) and
# named places with no LOC ID (jedha, thyferra, verpine). No LOC is
# invented for them.
FOUND_AT_LOC = {'ilum': 'LOC004', 'kashyyyk': 'LOC020',
                'mandalore': 'LOC006'}
GENERIC_SOURCES = {'mines', 'asteroids', 'urban', 'salvage', 'trade',
                   'farms', 'workshops', 'labs', 'shipyards'}
# Gate site materials (lib/core/sites.dart, 27 sites) with the sheet
# material they lexically match, where one does. Candidate only: the
# site material name stays the live string until a system joins them.
SITE_MATERIALS = [
    ('LOC001', 'rail induction coil', None),
    ('LOC002', 'vaporator mesh', None),
    ('LOC003', 'inscription glass', None),
    ('LOC004', 'kyber dust', 'MAT-3001'),
    ('LOC005', 'ichor resin', None),
    ('LOC006', 'scarred beskar filings', 'MAT-2003'),
    ('LOC007', 'gravity coupler', None),
    ('LOC008', 'spore silk', None),
    ('LOC009', 'restraint contacts', None),
    ('LOC010', 'sump pearls', None),
    ('LOC011', 'salt-polished stone', None),
    ('LOC012', 'Rakata ceramic', None),
    ('LOC013', 'mass lens', None),
    ('LOC014', 'storm insulation', None),
    ('LOC015', 'swamp opal', None),
    ('LOC016', 'hive chitin', None),
    ('LOC017', 'Massassi stone', None),
    ('LOC018', 'glacier horn', None),
    ('LOC019', 'canopy fiber', None),
    ('LOC020', 'heartwood resin', None),
    ('LOC021', 'cave quartz', None),
    ('LOC022', 'salvage wire', None),
    ('LOC024', 'rift glass', None),
    ('LOC025', 'pitted armor plate', None),
    ('LOC029', 'charter circuit', None),
    ('LOC030', 'delegate transponder', None),
    ('LOC034', 'keel memory wire', None),
]


def build_materials_join(sheets):
    rows, unmapped_places = [], set()
    for r in sheets['SGR_Materials']:
        locs, generic, unmapped = [], [], []
        for tok in r['FoundAt'].split('|'):
            if tok in FOUND_AT_LOC:
                locs.append(FOUND_AT_LOC[tok])
            elif tok in GENERIC_SOURCES:
                generic.append(tok)
            else:
                unmapped.append(tok)
                unmapped_places.add(tok)
        rows.append({
            'id': r['ID'], 'name': r['Name'], 'tier': r['Tier'],
            'base_form': r['BaseForm'], 'refined_form': r['RefinedForm'],
            'weight': r['Weight'],
            'tags': [t for t in r['Tags'].split('|') if t],
            'description': r['Description'],
            'sheet_found_at': r['FoundAt'],
            'loc_ids': locs, 'generic_sources': generic,
            'unmapped_places': unmapped,
        })
    return {'meta': fixture_meta(
                sheets, 'SGR Materials to LOC join fixture',
                'Name-only mapping, no economy wiring. FoundAt tokens '
                'map to LOC IDs only where the sheet names that '
                'place; generic source kinds and places with no LOC '
                'ID are listed, never invented. Site materials are '
                'the 27 gate-site strings; candidate sheet IDs are '
                'lexical matches only.'),
            'counts': {'materials': len(rows),
                       'materials_with_loc': sum(bool(r['loc_ids'])
                                                 for r in rows),
                       'site_materials': len(SITE_MATERIALS),
                       'unmapped_places': sorted(unmapped_places)},
            'materials': rows,
            'site_materials': [
                {'loc_id': loc, 'site_material': name,
                 'candidate_sheet_material_id': cand}
                for loc, name, cand in SITE_MATERIALS]}


# Relic trait flavour, authored 2026-12-30 for the 27 gate sites.
# Trait/protection flavour only: no alignment label and no corruption
# field, pending Nathan's provenance call. Site/relic/material names
# are the live strings from lib/core/sites.dart; the validator checks
# every row against that file and the seed LOC list.
RELIC_TRAITS = [
    ('LOC001', 'Coruscant', 'Senate blackout seal', 'rail induction coil',
     'damps recorded sound in a short radius',
     'worn against the skin it keeps a steady pulse through crowd noise',
     'seal face stays blank until pressed to a live terminal'),
    ('LOC002', 'Tatooine', 'Twin-sun lens', 'vaporator mesh',
     'splits harsh light into two readable shadows',
     'shades the eyes against glare and blowing sand',
     'never point it at a noon sun; the second shadow lingers'),
    ('LOC003', 'Mustafar', 'Cauterized warning shard', 'inscription glass',
     'grows warm near unstable ground and old inscriptions',
     'a held edge that sheds heat instead of taking it',
     'wrap it before carrying; the warning side faces outward'),
    ('LOC004', 'Ilum', 'Hush prism', 'kyber dust',
     'quiets echoing chambers to a single clear tone',
     'cold to the touch, it steadies breathing in thin air',
     'it rings faintly near kyber; silence means stop digging'),
    ('LOC005', 'Dathomir', 'Briarheart torque', 'ichor resin',
     'thorns along the band turn toward nearby ichor',
     'the band tightens before toxic mist thickens',
     'offered, never taken; clan law reads the wearer by it'),
    ('LOC006', 'Mandalore', 'Oathbound visor', 'scarred beskar filings',
     'keeps a spoken oath audible only to the wearer',
     'beskar-flecked glass that shrugs off sparks and grit',
     'an oath spoken through it is remembered by the clan'),
    ('LOC007', 'Nar Shaddaa', 'Contraband ledger', 'gravity coupler',
     'pages settle flat only for the hand that last balanced them',
     'a cover that resists scans and casual slicing',
     'debts written in it are collected by someone, eventually'),
    ('LOC008', 'Felucia', 'Mycelial mirror', 'spore silk',
     'shows the last large shape that crossed its reflection',
     'a silk-backed surface that filters spore-heavy air',
     'do not trust a familiar face in it; check the footprints'),
    ('LOC009', 'Kaelor', 'Mercy shackle', 'restraint contacts',
     'opens for a calm pulse and locks against a panicked one',
     'a restraint that cushions the wrist it binds',
     'Accord issue marks are filed off; the serial ghost remains'),
    ('LOC010', 'Nal Hutta', 'Tribute weight', 'sump pearls',
     'weighs exactly what the last bargain said it should',
     'dense enough to anchor a cloak against swamp wind',
     'kajidic factors recognize it; that cuts both ways'),
    ('LOC011', 'Ahch-To', 'First tide compass', 'salt-polished stone',
     'needle settles toward the nearest safe landing',
     'salt-crusted casing that shrugs off sea spray',
     'it points home only when the bearer stops asking'),
    ('LOC012', 'Lehon (Rakata Prime)', 'Empire spindle', 'Rakata ceramic',
     'turns slowly near Precursor mechanisms',
     'ceramic shell that stays cool in ruin heat',
     'never force the spin; the ruins answer in kind'),
    ('LOC013', 'Centerpoint Station', 'Axis pin', 'mass lens',
     'a dropped pin falls toward the station axis, not the deck',
     'a counterweight that steadies tools in odd gravity',
     'station crews log every pin; this one is unlogged'),
    ('LOC014', 'Kamino', 'Brood conductor', 'storm insulation',
     'carries a heartbeat rhythm through rain and hull noise',
     'insulated grip that sheds storm charge',
     'cloners ask after it by number, not by name'),
    ('LOC015', 'Naboo', 'Silt crown', 'swamp opal',
     'opal beads cloud when swamp water turns unsafe',
     'a circlet that keeps mist and insects from the eyes',
     'Gungan gift-craft; wearing it is a statement'),
    ('LOC016', 'Geonosis', 'Swarm relay', 'hive chitin',
     'chitin plates click in time with nearby machinery',
     'a relay shell that deadens foundry vibration',
     'workers read its clicking better than any gauge'),
    ('LOC017', 'Yavin 4', 'Rootbound tablet', 'Massassi stone',
     'roots etched in the stone lean toward buried chambers',
     'stone that stays dry under jungle rain',
     'copy the etchings before moving it; they shift'),
    ('LOC018', 'Hoth', 'Stillwinter talon', 'glacier horn',
     'frost forms on the claw before a storm front arrives',
     'a horn grip that keeps fingers working in deep cold',
     'the talon points downwind of shelter, not toward it'),
    ('LOC019', 'Endor', 'Watcher knot', 'canopy fiber',
     'knot loosens when the canopy goes silent',
     'fiber cord that holds weight without cutting bark',
     'Ewok-tied; untying it without leave is remembered'),
    ('LOC020', 'Kashyyyk', 'Sapstone bracer', 'heartwood resin',
     'resin veins brighten near wounded wroshyr',
     'a bracer that spreads climbing strain across the forearm',
     'Wookiee honour marks are carved inside, not outside'),
    ('LOC021', 'Alderaan', 'Unbroken signet', 'cave quartz',
     'quartz chimes softly in crystal caves',
     'a signet face that resists scratching and forgery',
     'delegates recognize the cut; so do cave guides'),
    ('LOC022', 'Jakku', 'Dead engine core', 'salvage wire',
     'ticks once when a nearby hull still holds charge',
     'a core casing that grounds stray current',
     'scavengers price it by the tick, not the weight'),
    ('LOC024', 'Unknown Regions', 'Absent star chart', 'rift glass',
     'charted stars fade where the rift has moved them',
     'rift-glass backing that resists tearing and static',
     'trust the blanks; they are the honest part'),
    ('LOC025', 'Outer Rim Fronts', 'Silent command chip',
     'pitted armor plate',
     'replays the last order it heard, once, at a whisper',
     'armored casing that survives field handling',
     'whose order it carries is a provenance question'),
    ('LOC029', 'Etti IV', 'Bearer seal', 'charter circuit',
     'seal warms for the charter holder it was issued to',
     'a badge-grade seal that resists copying',
     'Corporate Sector auditors ask for it by charter number'),
    ('LOC030', 'Raxus Prime', 'Quorum mask', 'delegate transponder',
     'mask voice carries evenly to every seat in a chamber',
     'a delegate mask that filters foundry-yard ash',
     'speaking through it puts words on the record'),
    ('LOC034', 'Corellia', 'First launch bell', 'keel memory wire',
     'rings in the voice of the last ship to leave its cradle',
     'a spring wound to survive a launch shock',
     'tug pilots mark the time of every unscheduled bell'),
]


def build_relic_traits(sheets):
    artifacts = [{'id': r['ID'], 'name': r['Name'], 'tier': r['Tier']}
                 for r in sheets['SGR_Sith_Artifacts']]
    rows = [{'loc_id': loc, 'site_name': site, 'relic_name': relic,
             'site_material': material, 'trait': trait,
             'protection_flavour': protection, 'handling': handling,
             'flavour_source': 'authored 2026-12-30'}
            for loc, site, relic, material, trait, protection, handling
            in RELIC_TRAITS]
    return {'meta': fixture_meta(
                sheets, 'SGR Relic trait flavour fixture',
                'Trait/protection flavour only. Alignment label and '
                'corruption fields are excluded pending Nathan\'s '
                'provenance call: corruption is assigned by '
                'provenance (source, previous owner, intent), never '
                'as a template stat. No gate wiring. The 5 sheet '
                'artifact samples are traceability only and are not '
                'merged into site rows; one sample effect cell is a '
                'sheet defect and is not carried over.'),
            'counts': {'sites': len(rows)},
            'sheet_artifact_samples': artifacts,
            'relics': rows}


def outputs(sheets):
    registry = build_registry(sheets)
    # PR 31 additions remain pinned until the upstream sheets absorb them.
    # Reject conflicts so a new export cannot silently replace reviewed content.
    fills = json.loads((ROOT/'test/fixtures/polish_pack.json').read_bytes())['registry_fills']
    used = set()
    for fill in fills:
        name, field, value = (fill[k] for k in ('name','field','value'))
        row = registry['gear'][name]
        if ((name,field) in used or field not in ('description','buff') or not value.strip()
                or row['tier'] != fill['tier'] or row[field] not in ('', value)):
            raise ValueError(f'Review registry amendment {name} / {field}')
        used.add((name,field))
        row[field] = value
    registry['meta']['batch3_fills'] = 'Reviewed PR 31 registry_fills in test/fixtures/polish_pack.json. Apply only to blank or identical cells. Awaiting upstream source sync.'
    return {
        'assets/gear_registry.json': registry,
        'assets/gate_loot_pools.json': build_pools(sheets,
                                                   registry['gear']),
        'test/fixtures/consumables.json': build_consumables(sheets),
        'test/fixtures/crafting.json': build_crafting(sheets),
        'test/fixtures/materials_loc_join.json':
            build_materials_join(sheets),
        'test/fixtures/relic_traits.json': build_relic_traits(sheets),
    }


def render(doc):
    return json.dumps(doc, indent=1, ensure_ascii=False) + '\n'


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    sheets = load_sheets()
    docs = outputs(sheets)
    if '--check' in argv:
        drift = []
        for rel, doc in docs.items():
            path = ROOT / rel
            if not path.exists() or path.read_text(
                    encoding='utf-8') != render(doc):
                drift.append(rel)
        for rel in drift:
            print(f'DRIFT {rel} differs from compiler output')
        print(f'{len(drift)} drifted output(s)')
        return 1 if drift else 0
    for rel, doc in docs.items():
        path = ROOT / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(render(doc), encoding='utf-8')
        print(f'wrote {rel}')
    reg = docs['assets/gear_registry.json']
    pools = docs['assets/gate_loot_pools.json']
    print(f"registry {reg['meta']['entries']} entries from "
          f"{reg['meta']['source_items']} source rows; "
          f"pools {pools['meta']['entries']} entries")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

# SGR ASSET SKILL 1
# gate-loot-pools-1200@7f6376e2adcd57a499d35f5547153f2a5dcdf5261200ebfc2593fc45a83b8ad6
# Output SHA-256 ed29b217ac146d4c1026b0e0ff5386fde43b91c25191f41dbc62a62a7f219953
# Tool Dart 3.14.4 and Python 3
# Source status source
# How Run python3 -B tools/gear_import.py with the pinned export, then repeat with --check. Keep conversion fixtures out of runtime equipment.
# Use gate-loot-pools-181@af87b986140cc2e1c1a051c9d8eb1d58d404f0acef6bf171360c12bf6a379db3 [data] Preserve the reviewed game entries and regenerate metadata.
# Provides [data] Verified gear data.
# See stamp.json for settings, input order and exact source hashes.
