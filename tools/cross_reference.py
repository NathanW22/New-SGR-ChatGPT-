"""Cross-reference validator for shipped SGR data.

One read-only checker over the tables every system joins against:
seed NPCs/locations, faction catalog/doctrine/names, gate sites, civic
polities, faction gear, the generated gear registry and gate loot
pools, generic STOCK, faction kits, crate themes/skills/beats
vocabularies, and the
story bank (including environment() inference, actor bridges and
forge pool lockstep), flight incidents, pressure fixtures,
gear-import provenance and the sheet conversion fixtures,
gate variety pools, location lore depth, narrator flavour cards,
the Aegis Accord crime/warrant/prison fixture, and the
Batch B engine-inputs fixture. It
parses Dart/Python/JSON data files as text (no imports of game code)
so it can run anywhere.

Checks are presence-aware: a table that is absent on this branch (for
example the gear registry before its PR merges) is reported as skipped
rather than failing CI for an unmerged PR, while a half-present pair
(registry without loot pools, catalog without STOCK wiring) is an
error. On a combined tree every check runs.

Run directly for a report; tools/test_cross_reference.py wraps it for CI.
Known, deliberate exceptions live in WAIVERS with reasons — an error is
only suppressed when its (check, key) pair is listed there, and the
test suite fails if a waiver stops being used (stale waiver).
"""
import ast
import hashlib
import json
import re
import sys
from pathlib import Path

# (check, key) -> reason. Every waiver is a deliberate, reviewed exception.
WAIVERS = {}

# Reviewed story-place labels that are deliberately not seed locations.
# Unlike a waiver (a suppressed error), a label here is a checked record:
# its kind must be known, it must not shadow a LOC name, and an unused
# label is a stale-record error.
PLACE_LABELS = {
    'Outer Rim': ('region',
                  'Regional label for the frontier case; the military '
                  'fronts are LOC025 Outer Rim Fronts, a different, '
                  'narrower place.'),
    'Forgotten moon': ('unlisted',
                       'Deliberately unlisted sanctuary moon; naming or '
                       'routing it would invent canon.'),
    'Gate perimeter': ('generic',
                       'Generic approach to any Gate, not one site.'),
}
PLACE_KINDS = {'region', 'unlisted', 'generic'}

# Reviewed seed species strings that are not in the NPC compiler catalog
# pool (lib/core/npc_catalog.dart `species`). The catalog pool is what the
# generator may draw; adding a string there would claim body/appearance
# assumptions and shift seeded draws, so seed-only identities are
# reviewed here instead: every seed species must join the catalog pool or
# carry a record below, records must stay in use, and deliberately
# distinct identities (Dathomirian vs Dathomirian Zabrak, the Precursor
# fragments vs the catalog construct) are never merged.
# value: (classification, reason)
SPECIES_REVIEW = {
    'Precursor-human hybrid': ('distinct', 'Zara Ven alone. Keep her ancestry out of ordinary rolls.'),
    'Sith Pureblood': ('distinct', 'Darth Vethis. Identity does not confer rank or powers.'),
    'Dathomirian': ('distinct',
                    'Nightsister-clan identity in seed; not generatable '
                    'until body/appearance assumptions are reviewed.'),
    'Dathomirian (Rattataki appearance)':
        ('distinct', 'Named-character appearance qualifier; kept '
                     'distinct from both Dathomirian rows.'),
    'Falleen': ('distinct', 'Named-character species, not in the '
                            'generator pool.'),
    'Hutt': ('distinct', 'Cartel species in seed; a generatable Hutt '
                         'needs reviewed body/appearance assumptions.'),
    'Weequay': ('distinct', 'Named-character species, not in the '
                            'generator pool.'),
    "Yoda's species": ('distinct', 'Deliberately unnamed in canon; '
                                   'never give it a catalog name.'),
    'Human (clone)': ('variant:Human', 'Clone provenance qualifier on '
                                       'a Human row.'),
    'Human (dark-side tainted)':
        ('variant:Human', 'Provenance/taint qualifier, not a species '
                          'change; corruption is by provenance.'),
    'Human (former Nightsister)':
        ('variant:Human', 'History qualifier on a Human row.'),
    'Human-replica droid': ('construct', 'Replica droid, not Human.'),
    'Kaleesh cyborg': ('distinct', 'Named-character cyborg identity.'),
    'Precursor fragment (non-corporeal)':
        ('construct', 'Fragment identity, distinct from the catalog '
                      'Precursor construct the generator draws.'),
    'Pure Precursor fragment (non-corporeal)':
        ('construct', 'Purest fragment identity; kept distinct from '
                      'the other fragment row.'),
    'Various': ('group', 'Group entry, not one body or species.'),
}

TIERS = {'E', 'D', 'C', 'B', 'A', 'S'}
RARITIES = {'common', 'uncommon', 'rare', 'legendary'}
GRADES = {'Worn', 'Serviceable', 'Reinforced', 'Precision', 'Masterwork',
          'Ascendant', 'Singular'}
# perkEffects domains: the four check domains plus 'growth', which is
# deliberately not a gear/check effect (limitless force potential).
PERK_DOMAINS = {'social', 'duel', 'force', 'engineering', 'growth'}

EFFECTS = {'saber', 'blaster', 'armor', 'aim', 'duel', 'force', 'social',
           'engineering'}
SLOTS = {'head', 'chest', 'legs', 'feet', 'main', 'off', 'back', 'neck',
         'ring', 'ring1', 'ring2', 'utility', 'utility1', 'utility2',
         'utility3'}
STANDING_GATES = {0, 5, 15, 30, 55, 80}
CASE_FIELDS = ['title', 'locations', 'details', 'beat', 'object', 'actor',
               'line', 'goal', 'tests', 'truths', 'faction', 'stages',
               'fallback', 'reward', 'actions']
PLACEHOLDERS = ['<redacted>', 'TBD', 'TODO', 'FIXME', 'Lorem ipsum']


class Report:
    def __init__(self):
        self.errors = []   # (check, key, message)
        self.waived = []   # (check, key, message, reason)
        self.skipped = []  # check families absent on this branch

    def error(self, check, key, message):
        reason = WAIVERS.get((check, key))
        if reason:
            self.waived.append((check, key, message, reason))
        else:
            self.errors.append((check, key, message))

    def ok(self):
        return not self.errors


def _read(root, rel):
    path = root / rel
    return path.read_text(encoding='utf-8') if path.exists() else ''


def _py_literal(src, name):
    """Extract a top-level `NAME = <literal>` assignment via ast."""
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == name
                for t in node.targets):
            return ast.literal_eval(node.value)
    return None


def _dart_map_keys(src, pattern):
    return re.findall(pattern, src, re.M)


def _json_no_dupes(text):
    """json.loads that also reports duplicate object keys.

    Item tables are name-keyed, so a duplicated name in the JSON text
    would silently overwrite the earlier entry at load time.
    """
    dupes = []

    def hook(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                dupes.append(key)
            obj[key] = value
        return obj

    return json.loads(text, object_pairs_hook=hook), dupes


def _catalog_classes(catalog_src):
    """Faction code -> class list, parsed from npc_catalog.dart text."""
    classes = {}
    for m in re.finditer(r'"([A-Z]{4})": \{', catalog_src):
        seg = catalog_src[m.start():m.start() + 4000]
        cm = re.search(r'"classes": \[(.*?)\]', seg, re.S)
        if cm:
            classes[m.group(1)] = re.findall(r'"([^"]+)"', cm.group(1))
    return classes


def check(root):
    root = Path(root)
    rep = Report()

    seed = json.loads(_read(root, 'assets/seed.json'))
    npcs, locations = seed['npcs'], seed['locations']
    loc_ids = [row['location_id'] for row in locations]
    loc_names = {row['name'] for row in locations}
    names = json.loads(_read(root, 'tools/faction_names.json'))
    catalog_src = _read(root, 'lib/core/npc_catalog.dart')
    catalog = set(_dart_map_keys(catalog_src, r'^  "([A-Z]{4})":'))
    doctrine_src = _read(root, 'lib/core/factions.dart')
    doctrine = set(_dart_map_keys(doctrine_src, r"^  '([A-Z]{4})':"))
    sites_src = _read(root, 'lib/core/sites.dart')
    civic_src = _read(root, 'lib/core/civic.dart')
    gear_src = _read(root, 'tools/faction_gear.py')
    progression_src = _read(root, 'tools/progression.py')
    bank_src = _read(root, 'lib/core/story_bank.dart')
    forge_src = _read(root, 'lib/core/story_forge.dart')

    # --- seed NPCs -----------------------------------------------------
    species_match = re.search(r'const species = \[(.*?)\];',
                              catalog_src, re.S)
    catalog_species = set(re.findall(r'"([^"]+)"', species_match.group(1))) \
        if species_match else set()
    species_review_used = set()
    seen_ids, seen_names = set(), {}
    for npc in npcs:
        nid = npc['npc_id']
        if nid in seen_ids:
            rep.error('seed.duplicate_id', nid, f'duplicate npc_id {nid}')
        seen_ids.add(nid)
        if npc['name'] in seen_names:
            rep.error('seed.duplicate_name', npc['name'],
                      f"{npc['name']} is both {seen_names[npc['name']]} "
                      f"and {nid}")
        seen_names.setdefault(npc['name'], nid)
        if not npc['key_traits'].strip():
            rep.error('seed.key_traits', nid, f'{nid} has empty key_traits')
        if not npc['loc_id'].strip():
            rep.error('seed.loc_id', nid, f'{nid} has empty loc_id')
        elif npc['loc_id'] not in loc_ids:
            rep.error('seed.loc_id', nid,
                      f"{nid} loc_id {npc['loc_id']} is not a location")
        if npc['faction_id'] not in catalog:
            rep.error('seed.faction', nid,
                      f"{nid} faction_id {npc['faction_id']!r} does not "
                      f'join the faction catalog')
        if not npc['species'].strip():
            rep.error('seed.species', nid, f'{nid} has empty species')
        elif npc['species'] in catalog_species:
            pass
        elif npc['species'] in SPECIES_REVIEW:
            species_review_used.add(npc['species'])
        else:
            rep.error('seed.species_join', nid,
                      f"{nid} species {npc['species']!r} joins neither "
                      f'the catalog pool nor SPECIES_REVIEW')
        voice = npc['dialogue_voice'].strip()
        if not voice or voice == '-':
            rep.error('seed.voice', nid, f'{nid} has no dialogue_voice')

    for species_name in sorted(set(SPECIES_REVIEW) - species_review_used):
        rep.error('seed.species_review', species_name,
                  f'SPECIES_REVIEW record {species_name!r} is stale: no '
                  f'seed NPC carries it')
    for species_name in sorted(set(SPECIES_REVIEW) & catalog_species):
        rep.error('seed.species_review', species_name,
                  f'SPECIES_REVIEW record {species_name!r} duplicates '
                  f'the catalog pool; remove the record')

    # --- locations -----------------------------------------------------
    if len(loc_ids) != len(set(loc_ids)):
        rep.error('location.duplicate_id', 'locations',
                  'duplicate location_id in seed')
    site_keys = {f'LOC{int(n):03d}' for n in
                 re.findall(r'loc\((\d+)\): Site\(', sites_src)}
    civic_keys = {f'LOC{int(n):03d}' for n in
                  re.findall(r'^  (\d+): Polity\(', civic_src, re.M)}
    housed = {npc['loc_id'] for npc in npcs if npc['loc_id'].strip()}
    for lid in loc_ids:
        if lid not in site_keys and lid not in housed:
            rep.error('location.unused', lid,
                      f'{lid} has no gate site and no seed NPCs')
    for lid in sorted(site_keys | civic_keys):
        if lid not in loc_ids:
            rep.error('location.undefined', lid,
                      f'{lid} has a site/civic row but no seed location')
    # Location lore is narrator-fed for every seed location, so a thin
    # or duplicated note is a content hole, not a style choice.
    lore_seen = {}
    for row in locations:
        lore = row.get('key_lore_notes', '').strip()
        if len(lore) < 150:
            rep.error('location.lore', row['location_id'],
                      f"{row['location_id']} key_lore_notes is "
                      f'{len(lore)} chars, want at least 150')
        if lore in lore_seen:
            rep.error('location.lore', row['location_id'],
                      f"{row['location_id']} lore duplicates "
                      f'{lore_seen[lore]}')
        lore_seen.setdefault(lore, row['location_id'])
        if re.search(r'(?i)\bmagic\b|\bvader\b', lore):
            rep.error('location.lore', row['location_id'],
                      f"{row['location_id']} lore breaks canon locks "
                      f'(the Force, never magic; no Vader labels)')
    for lid in ('LOC032', 'LOC033'):
        row = next((r for r in locations if r['location_id'] == lid), None)
        if row is not None and 'Do not teleport' not in \
                row.get('key_lore_notes', ''):
            rep.error('location.secrecy', lid,
                      f'{lid} lore lost its do-not-teleport secrecy note')

    # --- sites / civic -------------------------------------------------
    if site_keys != civic_keys:
        rep.error('site.civic_keys', 'sites',
                  f'site keys {sorted(site_keys)} != civic keys '
                  f'{sorted(civic_keys)}')
    for m in re.finditer(r"loc\((\d+)\): Site\(\s*'[^']+',\s*'[^']*',"
                         r"\s*'([^']*)'", sites_src):
        for code in m.group(2).split():
            if code not in catalog:
                rep.error('site.locals', f'LOC{int(m.group(1)):03d}',
                          f'site local {code} is not a catalog faction')
    for m in re.finditer(r'Polity\((.*?)\)\s*[,}]', civic_src, re.S):
        args = re.findall(r"'([^']*)'", m.group(1))
        if len(args) >= 4:
            for code in args[2].split() + args[3].split():
                if code not in doctrine:
                    rep.error('civic.ties', code,
                              f'civic partner/rival {code} has no doctrine '
                              f'row (civic ties() would crash)')

    # --- faction coverage ----------------------------------------------
    present = {npc['faction_id'] for npc in npcs}
    for code in sorted(catalog - {'NONE'}):
        if code not in present:
            rep.error('faction.coverage', code,
                      f'{code} has no seed NPCs')
    for code in sorted(names):
        if code not in catalog:
            rep.error('faction.names', code,
                      f'{code} in faction_names.json but not the catalog')
    # Doctrine coverage: bids()/gate orders iterate Doctrine keys only,
    # so a catalog faction without a Doctrine row never bids.
    for code in sorted(catalog - {'NONE'}):
        if code not in doctrine:
            rep.error('faction.doctrine', code,
                      f'{code} is in the catalog but has no Doctrine row '
                      f'(it can never bid or receive gate orders)')
    for code in sorted(doctrine):
        if code not in catalog:
            rep.error('faction.doctrine', code,
                      f'{code} has a Doctrine row but no catalog entry')
        if code not in names:
            rep.error('faction.doctrine', code,
                      f'{code} has a Doctrine row but no faction name')

    # --- gear ----------------------------------------------------------
    signatures = _py_literal(gear_src, 'SIGNATURES') or {}
    catalog_gear = _py_literal(gear_src, 'CATALOG') or {}
    base_gear = _py_literal(progression_src, 'GEAR') or {}
    item_names = {}
    bonus_by_name = {}
    for source, rows in (('GEAR', [(None, (n,) + tuple(v))
                                   for n, v in base_gear.items()]),
                         ('SIGNATURES', [(f, tuple(v))
                                         for f, v in signatures.items()]),
                         ('CATALOG', [(f, tuple(v)) for f, items
                                      in catalog_gear.items()
                                      for v in items])):
        for faction, row in rows:
            name, slot, effect, bonus = row[:4]
            if name in item_names:
                rep.error('gear.duplicate_name', name,
                          f'{name} defined in {item_names[name]} and '
                          f'{source}')
            item_names.setdefault(name, source)
            bonus_by_name.setdefault(name, bonus)
            if slot not in SLOTS:
                rep.error('gear.slot', name, f'{name} slot {slot!r} invalid')
            if effect not in EFFECTS:
                rep.error('gear.effect', name,
                          f'{name} effect {effect!r} invalid')
            if not isinstance(bonus, int) or not 1 <= bonus <= 15:
                rep.error('gear.bonus', name,
                          f'{name} bonus {bonus!r} outside 1..15')
            if faction is not None and faction not in names:
                rep.error('gear.faction', name,
                          f'{name} desk faction {faction} unknown')
            if source == 'CATALOG':
                price, minimum = row[4], row[5]
                if not isinstance(price, int) or price <= 0:
                    rep.error('gear.price', name,
                              f'{name} price {price!r} not positive')
                if minimum not in STANDING_GATES:
                    rep.error('gear.standing', name,
                              f'{name} standing gate {minimum!r} is not a '
                              f'faction tier threshold')
    for code in sorted(names):
        if code not in signatures and code not in catalog_gear:
            rep.error('gear.desk', code, f'{code} desk sells nothing')

    # --- gear registry + gate loot pools (presence-aware) ----------------
    registry = {}
    reg_text = _read(root, 'assets/gear_registry.json')
    pool_text = _read(root, 'assets/gate_loot_pools.json')
    if not reg_text and not pool_text:
        rep.skipped.append('gear registry/loot pools (assets absent)')
    elif not reg_text or not pool_text:
        rep.error('registry.pair', 'assets',
                  'gear_registry.json and gate_loot_pools.json must '
                  'ship together; only one is present')
    else:
        reg_doc, reg_dupes = _json_no_dupes(reg_text)
        for key in reg_dupes:
            rep.error('registry.duplicate_key', key,
                      f'duplicate JSON key {key!r} in gear_registry.json '
                      f'(name-keyed table would silently overwrite)')
        registry = reg_doc.get('gear', {})
        meta = reg_doc.get('meta', {})
        if meta.get('entries') not in (None, len(registry)):
            rep.error('registry.count', 'meta',
                      f"meta.entries {meta.get('entries')} != "
                      f'{len(registry)} registry items')
        ladder = meta.get('bonus_ladder', {})
        bump = meta.get('named_bonus_bump', 0)
        seen_item_ids = {}
        for name, row in registry.items():
            if name in item_names:
                rep.error('gear.duplicate_name', name,
                          f'{name} defined in {item_names[name]} and '
                          f'REGISTRY (name-keyed gear would shadow)')
            item_names.setdefault(name, 'REGISTRY')
            bonus_by_name.setdefault(name, row.get('bonus'))
            iid = row.get('id', '')
            if iid in seen_item_ids:
                rep.error('registry.duplicate_id', iid,
                          f'registry id {iid} used by '
                          f'{seen_item_ids[iid]} and {name}')
            seen_item_ids.setdefault(iid, name)
            if row.get('slot') not in SLOTS | {'either'}:
                rep.error('registry.slot', name,
                          f"{name} slot {row.get('slot')!r} invalid")
            if row.get('effect') not in EFFECTS:
                rep.error('registry.effect', name,
                          f"{name} effect {row.get('effect')!r} invalid")
            if row.get('tier') not in TIERS:
                rep.error('registry.tier', name,
                          f"{name} tier {row.get('tier')!r} not in E-S")
            if row.get('rarity') not in RARITIES:
                rep.error('registry.rarity', name,
                          f"{name} rarity {row.get('rarity')!r} invalid")
            if row.get('grade') not in GRADES:
                rep.error('registry.grade', name,
                          f"{name} grade {row.get('grade')!r} invalid")
            bonus = row.get('bonus')
            if not isinstance(bonus, int) or not 1 <= bonus <= 15:
                rep.error('registry.bonus', name,
                          f'{name} bonus {bonus!r} outside 1..15')
            elif row.get('tier') in ladder:
                want = ladder[row['tier']] + (bump if row.get('named')
                                              else 0)
                if bonus != want:
                    rep.error('registry.bonus', name,
                              f'{name} bonus {bonus} != ladder '
                              f"{row['tier']}={ladder[row['tier']]}"
                              f"{' + named bump' if row.get('named') else ''}")
            if row.get('named') and (row.get('rarity') != 'legendary'
                                     or row.get('grade') != 'Singular'):
                rep.error('registry.named', name,
                          f'named item {name} must be legendary/Singular, '
                          f"got {row.get('rarity')}/{row.get('grade')}")
        if not re.search(r'\bgear_registry\b', progression_src):
            rep.error('registry.wiring', 'tools/progression.py',
                      'registry asset present but progression.py never '
                      'loads it (bonuses would not resolve)')
        pool_doc, pool_dupes = _json_no_dupes(pool_text)
        for key in pool_dupes:
            rep.error('pools.duplicate_key', key,
                      f'duplicate JSON key {key!r} in gate_loot_pools.json')
        pools = pool_doc.get('pools', {})
        pool_meta = pool_doc.get('meta', {})
        ranks = pool_meta.get('ranks', [])
        roles = pool_meta.get('roles', [])
        bands = pool_meta.get('tier_bands', {})
        if sorted(pools) != sorted(ranks):
            rep.error('pools.ranks', 'pools',
                      f'pool ranks {sorted(pools)} != meta ranks '
                      f'{sorted(ranks)}')
        for rank, by_role in pools.items():
            if sorted(by_role) != sorted(roles):
                rep.error('pools.roles', rank,
                          f'pool {rank} roles {sorted(by_role)} != '
                          f'meta roles {sorted(roles)}')
            for role, entries in by_role.items():
                seen_pool = set()
                if not entries:
                    rep.error('pools.empty', f'{rank}/{role}',
                              f'loot pool {rank}/{role} is empty')
                for entry in entries:
                    pname = entry.get('name')
                    if pname in seen_pool:
                        rep.error('pools.duplicate', f'{rank}/{role}',
                                  f'{pname} appears twice in pool '
                                  f'{rank}/{role}')
                    seen_pool.add(pname)
                    weight = entry.get('weight')
                    if not isinstance(weight, int) or weight <= 0:
                        rep.error('pools.weight', f'{rank}/{role}',
                                  f'{pname} weight {weight!r} not a '
                                  f'positive integer')
                    item = registry.get(pname)
                    if item is None:
                        rep.error('pools.reference', f'{rank}/{role}',
                                  f'pool {rank}/{role} name {pname!r} '
                                  f'does not resolve in the registry')
                        continue
                    if item.get('named'):
                        rep.error('pools.named', f'{rank}/{role}',
                                  f'named item {pname} in pool '
                                  f'{rank}/{role}; named canon is '
                                  f'hand-placed loot, never pooled')
                    if rank in bands and item.get('tier') not in bands[rank]:
                        rep.error('pools.tier_band', f'{rank}/{role}',
                                  f"{pname} tier {item.get('tier')} "
                                  f'outside {rank} band {bands[rank]}')

    # --- generic STOCK ----------------------------------------------------
    factions_src = _read(root, 'tools/factions.py')
    stock = _py_literal(factions_src, 'STOCK') or {}
    # STOCK is built at import time: literal goods + signature names +
    # (when wired) catalog names. Model that union from text.
    stock_names = dict(stock)
    for row in signatures.values():
        stock_names.setdefault(row[0], (2000, 30))
    if catalog_gear:
        if not re.search(r'\bCATALOG\b', factions_src):
            rep.error('stock.wiring', 'tools/factions.py',
                      'faction CATALOG exists but factions.py never '
                      'merges it into STOCK (desks cannot sell it)')
        if not re.search(r'\bCATALOG\b', progression_src):
            rep.error('stock.wiring', 'tools/progression.py',
                      'faction CATALOG exists but progression.py never '
                      'merges it into GEAR (bonuses would not resolve)')
        for items in catalog_gear.values():
            for row in items:
                stock_names.setdefault(row[0], (row[4], row[5]))
    resolvable = set(item_names)  # GEAR + SIGNATURES + CATALOG + REGISTRY
    for name, terms in stock_names.items():
        if name not in resolvable:
            rep.error('stock.reference', name,
                      f'STOCK item {name!r} has no GEAR/registry entry '
                      f'(it would sell but grant nothing)')
        price, minimum = terms
        if not isinstance(price, int) or price <= 0:
            rep.error('stock.price', name,
                      f'STOCK {name} price {price!r} not positive')
        if minimum not in STANDING_GATES:
            rep.error('stock.standing', name,
                      f'STOCK {name} standing gate {minimum!r} is not a '
                      f'faction tier threshold')
    # Generic goods are the any-desk shelf: keep it stocked (12-20), keep
    # desk-exclusive names off it (the import-time merge would overwrite
    # the generic price and leak exclusivity), and keep prices anchored
    # to the bonus the good actually grants.
    if not 12 <= len(stock) <= 20:
        rep.error('stock.generic_count', 'STOCK',
                  f'generic STOCK has {len(stock)} goods, want 12-20')
    exclusive_names = {row[0] for row in signatures.values()} | {
        row[0] for items in catalog_gear.values() for row in items}
    for name, (price, _minimum) in stock.items():
        if name in exclusive_names:
            rep.error('stock.exclusive', name,
                      f'generic STOCK good {name!r} is a desk-exclusive '
                      f'item; generic listing would leak the desk')
        bonus = bonus_by_name.get(name)
        if isinstance(bonus, int) and isinstance(price, int) and \
                not 75 * bonus <= price <= 500 * bonus:
            rep.error('stock.price_anchor', name,
                      f'STOCK {name} price {price} is outside the '
                      f'75-500 credits-per-bonus band for bonus {bonus}')


    # --- faction kits ----------------------------------------------------
    # npc_catalog.dart factionKits: every catalog faction except NONE
    # carries an origin + five-item pool the compiler draws three from.
    # Kit names must resolve in GEAR/signatures/catalog/registry or they
    # grant nothing, and registry kit items stay generic tier E-C --
    # named canon and desk rewards are never issue gear.
    kit_match = re.search(
        r'const factionKits = <String, \(String, String\)>\{(.*?)\n\};',
        catalog_src, re.S)
    kits = {}
    if kit_match:
        kits = {code: pool.split('|') for code, _origin, pool in re.findall(
            r"'([A-Z]{4})': \('([^']+)', '([^']+)'\)", kit_match.group(1))}
    for code in sorted((catalog - {'NONE'}) - set(kits)):
        rep.error('kit.coverage', code,
                  f'{code} has no faction kit in npc_catalog.dart')
    for code in sorted(set(kits) - catalog):
        rep.error('kit.coverage', code,
                  f'faction kit for {code}, which is not in the catalog')
    for code, pool in sorted(kits.items()):
        if len(pool) != 5:
            rep.error('kit.pool', code,
                      f'{code} kit pool has {len(pool)} items, want 5')
        if len(set(pool)) != len(pool):
            rep.error('kit.pool', code, f'{code} kit pool repeats an item')
        for name in pool:
            if registry and name not in resolvable:
                rep.error('kit.reference', name,
                          f'{code} kit item {name!r} has no GEAR/'
                          f'signature/catalog/registry entry (it would '
                          f'be carried but grant nothing)')
            row = registry.get(name)
            if row is not None and (row.get('named')
                                    or row.get('tier') not in {'E', 'D', 'C'}):
                rep.error('kit.tier', name,
                          f"{code} kit item {name} is registry tier "
                          f"{row.get('tier')}"
                          f"{' named' if row.get('named') else ''}; kits "
                          f'stay generic tier E-C')

    # --- crate themes / skills / beats / perks vocabularies ---------------
    stats = _py_literal(progression_src, 'STATS') or ()
    skills = _py_literal(progression_src, 'SKILLS') or {}
    for name, (effect, value) in skills.items():
        if effect not in EFFECTS:
            rep.error('skills.effect', name,
                      f'skill {name} effect {effect!r} invalid')
        # effects() sums skills into the totals duel() reads as the
        # equipped-weapon gate, so a saber/blaster skill would arm a
        # character who carries no weapon.
        if effect in ('saber', 'blaster'):
            rep.error('skills.weapon_gate', name,
                      f'skill {name} grants {effect!r}, which duel() '
                      f'reads as carrying that weapon')
        if not isinstance(value, int) or not 1 <= value <= 6:
            rep.error('skills.value', name,
                      f'skill {name} value {value!r} outside 1-6 '
                      f'(the shipped skill anchor)')
    # Five unlock slots (levels 10-50) need real choice depth, and every
    # check domain plus aim/armor needs at least one skill.
    if len(skills) < 10:
        rep.error('skills.count', 'SKILLS',
                  f'SKILLS has {len(skills)} entries, want at least 10 '
                  f'for the five unlock slots')
    skill_effects = {effect for effect, _ in skills.values()}
    for domain in sorted({'social', 'engineering', 'force', 'duel',
                          'aim', 'armor'} - skill_effects):
        rep.error('skills.coverage', domain,
                  f'no skill grants {domain!r}')
    themes = _py_literal(progression_src, 'THEMES') or {}
    theme_fn = re.search(r'def theme\(pc\):(.*?)\n\n\n', progression_src,
                         re.S)
    theme_returns = set(re.findall(r"'([a-z_]+)'", theme_fn.group(1))) \
        if theme_fn else set()
    # theme() keyword labels ('jedi', 'pilot', ...) share the literal
    # pool with family names; only family-shaped returns matter here:
    # every THEMES family must be returnable, and no returned family
    # may lack a pool (crate() would KeyError).
    for family in themes:
        if theme_returns and family not in theme_returns:
            rep.error('themes.unreachable', family,
                      f'crate theme {family} is never returned by '
                      f'theme()')
    for family, items in themes.items():
        seen_theme = set()
        for name, slot, effect in items:
            if name in seen_theme:
                rep.error('themes.duplicate', family,
                          f'{name} appears twice in theme {family}')
            seen_theme.add(name)
            if slot not in SLOTS:
                rep.error('themes.slot', name,
                          f'theme item {name} slot {slot!r} invalid')
            if effect not in EFFECTS:
                rep.error('themes.effect', name,
                          f'theme item {name} effect {effect!r} invalid')
    beats = _py_literal(progression_src, 'BEATS') or {}
    for stat in beats:
        if stat not in stats:
            rep.error('beats.stat', stat,
                      f'BEATS key {stat!r} is not a progression stat')
    # Every stat has an authored beat; the generic fallback in manage()
    # is a safety net, not a substitute for a missing row.
    if beats and set(beats) != set(stats):
        rep.error('beats.coverage', 'BEATS',
                  f'BEATS covers {sorted(beats)}, want every stat '
                  f'{sorted(stats)}')
    if len(set(beats.values())) != len(beats):
        rep.error('beats.coverage', 'BEATS', 'BEATS repeats a beat text')
    checks_vocab = _py_literal(progression_src, 'CHECKS') or {}
    perks = _py_literal(progression_src, 'PERKS') or {}
    for domain in perks:
        if domain not in checks_vocab:
            rep.error('perks.domain', domain,
                      f'PERKS domain {domain!r} has no CHECKS pair')
    mechanics_src = _read(root, 'lib/core/character_mechanics.dart')
    perk_match = re.search(r'perkEffects = <String,String>\{(.*?)\}',
                           mechanics_src, re.S)
    if perk_match:
        for perk, domain in re.findall(r"'([^']+)':'([^']+)'",
                                       perk_match.group(1)):
            if domain not in PERK_DOMAINS:
                rep.error('perks.effect', perk,
                          f'perk {perk!r} domain {domain!r} invalid')

    # --- story bank ------------------------------------------------------
    case_keys = re.findall(r"^  '([a-z_]+)': \{", bank_src, re.M)
    lock_match = re.search(r"'case': \[([^\]]*)\]", forge_src)
    lock_keys = re.findall(r"'([a-z_]+)'", lock_match.group(1)) \
        if lock_match else []
    if sorted(case_keys) != sorted(lock_keys):
        rep.error('story.locks', 'cases',
                  f'story_bank cases {sorted(case_keys)} != storyLocks '
                  f'{sorted(lock_keys)}')
    place_labels_used = set()
    blocks = re.split(r"^  '(?=[a-z_]+': \{)", bank_src, flags=re.M)[1:]
    for key, block in zip(case_keys, blocks):
        for field in CASE_FIELDS:
            if f"'{field}':" not in block:
                rep.error('story.schema', key,
                          f'case {key} missing field {field}')
        for field, want in (('details', 3), ('tests', 2), ('truths', 2),
                            ('stages', 3), ('actions', 6)):
            m = re.search(rf"'{field}': \[(.*?)\n    \]", block, re.S)
            got = len(re.findall(r"'[^']*'", m.group(1))) if m else 0
            if got != want:
                rep.error('story.schema', key,
                          f'case {key} {field} has {got} entries, '
                          f'want {want}')
        actions = re.search(r"'actions': \[(.*?)\n    \]", block, re.S)
        if actions:
            for action in re.findall(r"'([^']*)'", actions.group(1)):
                if '|' not in action:
                    rep.error('story.schema', key,
                              f'case {key} action lacks cost divider: '
                              f'{action[:40]}')
        locs = re.search(r"'locations': \[([^\]]*)\]", block, re.S)
        if locs:
            for place in re.findall(r"'([^']+)'", locs.group(1)):
                head = place.split(' · ')[0].strip()
                if head in loc_names:
                    pass
                elif head in PLACE_LABELS:
                    place_labels_used.add(head)
                else:
                    rep.error('story.place', head,
                              f'case {key} place {head!r} is not a seed '
                              f'location or a reviewed PLACE_LABELS '
                              f'record')

    # environment() inference must cover exactly the case set: a case
    # with no environment pattern is unreachable by location, and a
    # pattern naming a non-case would force an invalid lock. (This is
    # the defect class where the bank grew but environment() did not.)
    env_match = re.search(
        r'String\? environment\(String location\) \{.*?'
        r'for \(final e in \{(.*?)\}\.entries\)', forge_src, re.S)
    env_patterns = re.findall(r"'([a-z_]+)':\s*'([^']+)'",
                              env_match.group(1)) if env_match else []
    env_keys = [key for key, _ in env_patterns]
    if sorted(env_keys) != sorted(case_keys):
        rep.error('story.environment', 'environment',
                  f'environment() keys {sorted(env_keys)} != story '
                  f'cases {sorted(case_keys)}')

    def environment(location):
        lowered = location.lower()
        for key, pattern in env_patterns:
            if re.search(pattern, lowered):
                return key
        return None

    authored = {}
    for key, block in zip(case_keys, blocks):
        locs = re.search(r"'locations': \[([^\]]*)\]", block, re.S)
        authored[key] = re.findall(r"'([^']+)'", locs.group(1)) \
            if locs else []
    for key, places in authored.items():
        for place in places:
            inferred = environment(place)
            # A place authored for two cases (shared site) may infer
            # either; inferring a third case would force the wrong
            # scene or throw 'Case incompatible with location'.
            if inferred is not None and inferred != key \
                    and place not in authored.get(inferred, []):
                rep.error('story.environment', key,
                          f'case {key} place {place!r} infers '
                          f'{inferred}, which does not author it')
    # Actor bridges: forge() locks {class, faction} for the NPC
    # compiler. Class-actors must be NONE catalog classes; named
    # actors must carry an actorClass/actorFaction split naming a
    # real class of that faction, or no eligible NPC can be compiled.
    classes = _catalog_classes(catalog_src)
    for key, block in zip(case_keys, blocks):
        actor = re.search(r"'actor': '([^']+)'", block)
        actor_class = re.search(r"'actorClass': '([^']+)'", block)
        actor_faction = re.search(r"'actorFaction': '([^']+)'", block)
        if not actor:
            continue
        if bool(actor_class) != bool(actor_faction):
            rep.error('story.actor', key,
                      f'case {key} actor {actor.group(1)!r} has only '
                      f'one of actorClass/actorFaction')
        elif actor_class:
            faction = actor_faction.group(1)
            if faction not in classes:
                rep.error('story.actor', key,
                          f'case {key} actorFaction {faction} is not a '
                          f'catalog faction')
            elif actor_class.group(1) not in classes[faction]:
                rep.error('story.actor', key,
                          f"case {key} actorClass "
                          f"{actor_class.group(1)!r} is not a {faction} "
                          f'catalog class')
        elif actor.group(1) not in classes.get('NONE', []):
            rep.error('story.actor', key,
                      f'case {key} actor {actor.group(1)!r} is not a '
                      f'NONE catalog class and has no actorClass/'
                      f'actorFaction split')


    # --- story forge pools ---------------------------------------------
    # storyLocks values are drawn by index and then looked up in the
    # motives/voices/costs maps (and the pace stage-clock map) with no
    # fallback: a lock value without its map row ships a null motive,
    # voice or stake, and a pace without minutes crashes forge().
    # Approach is a schema width (six case actions, six checks), not a
    # flavour pool, so it stays exactly six.
    def _lock_pool(name):
        m = re.search(rf"'{name}': \[([^\]]*)\]", forge_src)
        return re.findall(r"'([a-z_]+)'", m.group(1)) if m else []

    def _forge_map(name):
        m = re.search(rf"const {name} = \{{(.*?)\n\}};", forge_src, re.S)
        return re.findall(r"^  '([a-z_]+)':", m.group(1), re.M) \
            if m else []

    for pool, map_name in (('motive', 'motives'), ('voice', 'voices'),
                           ('complication', 'costs')):
        values, rows = _lock_pool(pool), _forge_map(map_name)
        if len(values) < 8:
            rep.error('story.pool', pool,
                      f'storyLocks {pool} has {len(values)} values, '
                      f'want at least 8')
        if len(set(values)) != len(values):
            rep.error('story.pool', pool,
                      f'storyLocks {pool} repeats a value')
        if sorted(values) != sorted(rows):
            rep.error('story.pool', pool,
                      f'storyLocks {pool} {sorted(values)} != {map_name} '
                      f'rows {sorted(rows)} (lockstep required)')
    pace_values = _lock_pool('pace')
    clock_match = re.search(r"const \{(.*?)\}\[phase\]!;", forge_src, re.S)
    clock_rows = re.findall(r"'([a-z_]+)': (\d+)", clock_match.group(1)) \
        if clock_match else []
    if len(pace_values) < 8 or sorted(pace_values) != \
            sorted(k for k, _ in clock_rows):
        rep.error('story.pool', 'pace',
                  f'storyLocks pace {sorted(pace_values)} != stage-clock '
                  f'rows {sorted(k for k, _ in clock_rows)}')
    if any(int(minutes) <= 0 for _, minutes in clock_rows):
        rep.error('story.pool', 'pace',
                  'a pace stage clock is not positive')
    if len(_lock_pool('approach')) != 6:
        rep.error('story.pool', 'approach',
                  'storyLocks approach must stay six: it indexes each '
                  "case's six actions and the six resolution checks")

    # --- flight incidents ------------------------------------------------
    # incident() zips cumulative edges against INCIDENTS keys: an
    # incident past the last edge is validated but never drawn, and an
    # edge list that does not end at 100 strands some rolls.
    flight_src = _read(root, 'tools/flight.py')
    if not flight_src:
        rep.skipped.append('flight incidents (tools/flight.py absent)')
    else:
        incidents = _py_literal(flight_src, 'INCIDENTS') or {}
        responses = _py_literal(flight_src, 'RESPONSES') or {}
        if len(incidents) < 12:
            rep.error('flight.incidents', 'INCIDENTS',
                      f'INCIDENTS has {len(incidents)} rows, want at '
                      f'least 12')
        if len(set(incidents.values())) != len(incidents) or \
                any(len(text) < 30 for text in incidents.values()):
            rep.error('flight.incidents', 'INCIDENTS',
                      'incident prose must be distinct and substantive')
        edge_match = re.search(r'zip\(\(([0-9,]+)\),INCIDENTS\)',
                               flight_src)
        edges = [int(e) for e in edge_match.group(1).split(',')] \
            if edge_match else []
        if len(edges) != len(incidents) or not edges or \
                edges[-1] != 100 or \
                any(b <= a for a, b in zip(edges, edges[1:])):
            rep.error('flight.incidents', 'edges',
                      f'incident draw edges {edges} do not cover '
                      f'{len(incidents)} incidents up to 100')
        for code, row in responses.items():
            if len(row) != 5 or not all(
                    isinstance(v, int) and v >= 0 for v in row[1:]):
                rep.error('flight.responses', code,
                          f'response {code} row {row!r} is malformed')

    # --- pressure fixtures ---------------------------------------------
    # test/fixtures/pressure_cases.json is the 1.11 fixture pack the
    # parallel-development guide invites. Presence-aware: a tree
    # without the pack skips; a present pack must cover the required
    # kinds, keep masked identities out of public labels, and point
    # its shared site at a place two story cases actually author.
    fixture_src = _read(root, 'test/fixtures/pressure_cases.json')
    if not fixture_src:
        rep.skipped.append('pressure fixtures (absent)')
    else:
        try:
            pack, dupes = _json_no_dupes(fixture_src)
        except ValueError:
            pack, dupes = {}, ['unparseable']
        if dupes:
            rep.error('fixture.schema', 'pressure_cases',
                      f'fixture pack has duplicate keys {dupes}')
        fixture_cases = pack.get('cases') or []
        kinds = [c.get('kind') for c in fixture_cases
                 if isinstance(c, dict)]
        for kind in ('masked-contact', 'shared-site', 'expired-offer',
                     'unavailable-actor', 'tie', 'no-verified-berth'):
            if kind not in kinds:
                rep.error('fixture.coverage', kind,
                          f'pressure fixture pack has no {kind} case')
        ids = [c.get('id') for c in fixture_cases if isinstance(c, dict)]
        if len(set(ids)) != len(ids):
            rep.error('fixture.schema', 'ids',
                      'pressure fixture ids repeat')
        for case in fixture_cases:
            if not isinstance(case, dict):
                continue
            cid, expect = case.get('id'), case.get('expect') or {}
            include = set(expect.get('choices_include') or [])
            exclude = set(expect.get('choices_exclude') or [])
            if include & exclude:
                rep.error('fixture.schema', cid,
                          f'{cid} both includes and excludes '
                          f'{sorted(include & exclude)}')
            snapshot = case.get('snapshot')
            if snapshot is not None:
                records = snapshot.get('records') or {}
                scene = records.get('context_pack') or {}
                labels = scene.get('choices') or []
                for secret in expect.get('private_absent') or []:
                    if any(secret in label for label in labels):
                        rep.error('fixture.masked', cid,
                                  f'{cid} public choice label leaks '
                                  f'private identity {secret!r}')
                if case.get('kind') == 'masked-contact':
                    people = (records.get('npcs') or {}).get(
                        'records') or []
                    if not any(n.get('identity_known') is False
                               for n in people):
                        rep.error('fixture.masked', cid,
                                  'masked-contact case has no actor '
                                  'with identity_known false')
                if case.get('kind') == 'expired-offer':
                    rules = scene.get('action_rules') or {}
                    if not any(isinstance(r, dict) and 'expires' in r
                               for r in rules.values()):
                        rep.error('fixture.schema', cid,
                                  'expired-offer case has no expires '
                                  'rule')
            for request in case.get('forge_requests') or []:
                place = request.get('location')
                authors = [k for k, places in authored.items()
                           if place in places]
                if len(authors) < 2:
                    rep.error('fixture.shared_site', cid,
                              f'shared-site place {place!r} is authored '
                              f'by {authors}, want at least two cases')
                locked = (request.get('locks') or {}).get('case')
                if locked not in authors:
                    rep.error('fixture.shared_site', cid,
                              f'shared-site lock {locked!r} does not '
                              f'author {place!r}')

    for label, (kind, _reason) in sorted(PLACE_LABELS.items()):
        if kind not in PLACE_KINDS:
            rep.error('story.place_label', label,
                      f'PLACE_LABELS {label!r} kind {kind!r} is not '
                      f'one of {sorted(PLACE_KINDS)}')
        if label in loc_names:
            rep.error('story.place_label', label,
                      f'PLACE_LABELS {label!r} shadows a seed location '
                      f'name; remove the label record')
        if label not in place_labels_used:
            rep.error('story.place_label', label,
                      f'PLACE_LABELS record {label!r} is stale: no '
                      f'story case uses it')

    # --- gate variety pools ----------------------------------------------
    # Laws/traits/forms are pure data pools consumed by Gate.generate and
    # the narrator options list. Presence-aware: a tree without the pool
    # files (or without the named trait/form pools) skips, so unmerged
    # branches do not false-red; a present pool must stay at or above
    # the shipped variety floor with distinct, well-shaped entries.
    inhabitants_src = _read(root, 'lib/core/inhabitants.dart')
    gate_src = _read(root, 'lib/core/gate.dart')
    generation_src = _read(root, 'lib/core/generation.dart')
    law_match = re.search(r'const gateLaws = \{(.*?)\n\};',
                          inhabitants_src, re.S)
    if not law_match:
        rep.skipped.append('gate pools (gateLaws absent)')
    else:
        laws = re.findall(r"'([^']+)': '([^']+)'", law_match.group(1))
        if len(laws) < 18:
            rep.error('gate.laws', 'gateLaws',
                      f'gateLaws has {len(laws)} laws, want at least 18')
        if len({k for k, _ in laws}) != len(laws) or \
                len({v for _, v in laws}) != len(laws):
            rep.error('gate.laws', 'gateLaws',
                      'gateLaws keys and law texts must be distinct')
        for key, text in laws:
            if not re.fullmatch(r'[A-Z][a-z]+', key) or len(text) < 12:
                rep.error('gate.laws', key,
                          f'gate law {key!r}: {text!r} is malformed')
        # Laws with engine mechanics must stay in the pool, and every
        # law must stay reachable from the narrator options list.
        for key in re.findall(r"classification == '([^']+)'", gate_src):
            if key not in {k for k, _ in laws}:
                rep.error('gate.laws', key,
                          f'gate.dart special-cases classification '
                          f'{key}, which is not a gateLaws key')
        if generation_src and 'gateLaws.keys' not in generation_src:
            rep.error('gate.laws', 'generation',
                      'generation.dart no longer offers gateLaws.keys '
                      'as classifications; new laws would be unreachable')
    for pool_name, floor in (('guardianTraits', 12), ('relicForms', 10)):
        pool_match = re.search(
            rf'const {pool_name} = \[(.*?)\n\];', gate_src, re.S)
        if not pool_match:
            rep.skipped.append(f'gate pools ({pool_name} absent)')
            continue
        entries = re.findall(r"'([^']+)'", pool_match.group(1))
        if len(entries) < floor:
            rep.error('gate.pool', pool_name,
                      f'{pool_name} has {len(entries)} entries, '
                      f'want at least {floor}')
        if len(set(entries)) != len(entries):
            rep.error('gate.pool', pool_name,
                      f'{pool_name} repeats an entry')
        for entry in entries:
            shape = (r'[A-Z][A-Za-z-]+( [a-z-]+)*'
                     if pool_name == 'guardianTraits'
                     else r'[a-z]+( [a-z]+)*')
            if not re.fullmatch(shape, entry):
                rep.error('gate.pool', pool_name,
                          f'{pool_name} entry {entry!r} is malformed')
        if gate_src.count(pool_name) < 2:
            rep.error('gate.pool', pool_name,
                      f'{pool_name} is defined but never drawn from '
                      f'in gate.dart')

    # --- narrator flavour cards -------------------------------------------
    # factionCards/locationCards in narrative_context.dart, selected by
    # narratorCards() and wired into generateScene. Presence-aware: a
    # tree without the cards skips; present cards must cover exactly
    # the catalog factions (except NONE) and the seed locations, stay
    # substantive, and keep hidden places narrator-only.
    narrative_src = _read(root, 'lib/core/narrative_context.dart')
    faction_match = re.search(
        r'const factionCards = <String, String>\{(.*?)\n\};',
        narrative_src, re.S)
    location_match = re.search(
        r'const locationCards = <String, String>\{(.*?)\n\};',
        narrative_src, re.S)
    if not faction_match and not location_match:
        rep.skipped.append('narrator cards (absent)')
    else:
        if bool(faction_match) != bool(location_match):
            rep.error('cards.pair', 'narrative_context',
                      'factionCards and locationCards must ship together')
        faction_cards = dict(re.findall(
            r"'([A-Z]{4})': '([^']+)'",
            faction_match.group(1) if faction_match else ''))
        location_cards = dict(re.findall(
            r"'(LOC\d{3})': '([^']+)'",
            location_match.group(1) if location_match else ''))
        for code in sorted((catalog - {'NONE'}) - set(faction_cards)):
            rep.error('cards.faction', code,
                      f'{code} has no narrator faction card')
        for code in sorted(set(faction_cards) - catalog):
            rep.error('cards.faction', code,
                      f'narrator card for {code}, not in the catalog')
        if 'NONE' in faction_cards:
            rep.error('cards.faction', 'NONE',
                      'NONE is deliberately uncarded; the unaffiliated '
                      'speak as individuals')
        for lid in sorted(set(loc_ids) - set(location_cards)):
            rep.error('cards.location', lid,
                      f'{lid} has no narrator location card')
        for lid in sorted(set(location_cards) - set(loc_ids)):
            rep.error('cards.location', lid,
                      f'narrator card for {lid}, not a seed location')
        for kind, cards in (('faction', faction_cards),
                            ('location', location_cards)):
            for key, text in sorted(cards.items()):
                if len(text) < 100:
                    rep.error('cards.thin', key,
                              f'{kind} card {key} is {len(text)} chars, '
                              f'want at least 100')
                if re.search(r'(?i)\bmagic\b|\bvader\b', text):
                    rep.error('cards.canon', key,
                              f'{kind} card {key} breaks canon locks '
                              f'(the Force, never magic; no Vader labels)')
        for lid in ('LOC027', 'LOC028', 'LOC032', 'LOC033'):
            text = location_cards.get(lid, '')
            if text and 'never' not in text.lower():
                rep.error('cards.secrecy', lid,
                          f'{lid} card must carry narrator-only secrecy '
                          f'guidance')
            if re.search(r'(?i)password|door-sentence|well-door', text):
                rep.error('cards.secrecy', lid,
                          f'{lid} card leaks a door secret; cards guide '
                          f'voice, never routing')
        if generation_src and 'narratorCards(' not in generation_src:
            rep.error('cards.wiring', 'generation',
                      'narrator cards exist but generateScene never '
                      'selects them')


    # --- gear-import provenance + conversion fixtures ------------------
    # Provisional sheet conversions live in test/fixtures until a
    # receiving system exists; they must never become live truth by
    # accident, so they are shape/reference-checked here and kept out
    # of the pubspec asset bundle. Presence-aware like the registry:
    # absent on a branch is skipped, half-present is an error.
    fixture_files = ('consumables', 'crafting', 'materials_loc_join',
                     'relic_traits')
    fixture_texts = {name: _read(root, f'test/fixtures/{name}.json')
                     for name in fixture_files}
    export_path = root / 'test/fixtures/sheet_export.json'
    stamp_text = _read(root, 'test/fixtures/sheet_export.stamp.json')
    if not any(fixture_texts.values()) and not stamp_text:
        rep.skipped.append('sheet conversion fixtures (absent)')
    elif not all(fixture_texts.values()) or not stamp_text \
            or not export_path.exists():
        rep.error('fixtures.pair', 'test/fixtures',
                  'conversion fixtures, sheet export and stamp must '
                  'ship together; only some are present')
    else:
        stamp = json.loads(stamp_text)
        digest = hashlib.sha256(export_path.read_bytes()).hexdigest()
        if digest != stamp.get('sha256'):
            rep.error('fixtures.stamp', 'sheet_export.json',
                      'sheet export does not hash to its stamp; create '
                      'a new input revision and update the pin')
        export = json.loads(export_path.read_text(encoding='utf-8'))
        sheet_rows = {name: [dict(zip(hdr, row)) for row in rows]
                      for name, _tab, hdr, rows in export['sheets']}
        if stamp.get('sheets') != {n: len(r) for n, r in
                                   sheet_rows.items()}:
            rep.error('fixtures.stamp', 'sheets',
                      'stamp sheet counts disagree with the export')
        reg_meta = {}
        if reg_text:
            reg_meta = json.loads(reg_text).get('meta', {})
        for where, meta in (('gear_registry.json', reg_meta),):
            if meta.get('generator') != 'tools/gear_import.py' \
                    or meta.get('input', {}).get('sha256') \
                    != stamp.get('sha256'):
                rep.error('registry.provenance', where,
                          f'{where} meta lacks compiler/input '
                          'provenance matching the pinned sheet export')
            dropped = {d.get('id') for d in
                       meta.get('dropped_duplicates', [])}
            if meta.get('source_items', 0) - meta.get('entries', 0) \
                    != len(dropped):
                rep.error('registry.provenance', where,
                          'dropped_duplicates do not account for '
                          'source_items - entries')
            registry_ids = {row.get('id') for row in registry.values()}
            if dropped & registry_ids:
                rep.error('registry.provenance', where,
                          f'dropped duplicate IDs {sorted(dropped & registry_ids)} '
                          'also appear in the registry')
        if 'test/fixtures' in _read(root, 'pubspec.yaml'):
            rep.error('fixtures.bundled', 'pubspec.yaml',
                      'conversion fixtures must not be bundled as '
                      'live assets until a receiving system exists')
        docs = {}
        for name, text in fixture_texts.items():
            doc, dupes = _json_no_dupes(text)
            docs[name] = doc
            for key in dupes:
                rep.error('fixtures.duplicate_key', name,
                          f'duplicate JSON key {key!r} in {name}.json')
            meta = doc.get('meta', {})
            if meta.get('status') != 'fixture' \
                    or meta.get('input', {}).get('sha256') \
                    != stamp.get('sha256'):
                rep.error('fixtures.provenance', name,
                          f'{name}.json meta is not a stamped fixture')
            if re.search(r'(?i)\bmagic\b|\bvader\b', text):
                rep.error('fixtures.canon', name,
                          f'{name}.json breaks canon locks (the Force, '
                          'never magic; no Vader labels)')
        token_re = re.compile(
            r'^[a-z_]+(:[a-z0-9_]+)*([+-](\d+d\d+|\d+))?$')
        consumables = docs['consumables'].get('consumables', [])
        sheet_csm = {r['ID']: r for r in sheet_rows['SGR_Consumables']}
        if len(consumables) != len(sheet_csm):
            rep.error('fixtures.count', 'consumables',
                      f'{len(consumables)} consumables != '
                      f'{len(sheet_csm)} sheet rows')
        for row in consumables:
            src = sheet_csm.get(row.get('id'))
            if src is None or row.get('sheet_effect') != src['Effect'] \
                    or row.get('sheet_duration') != src['Duration']:
                rep.error('fixtures.traceability', row.get('id'),
                          'consumable does not trace to its sheet row')
            for tok in row.get('effect_tokens', []):
                if not token_re.match(tok):
                    rep.error('fixtures.effect_token', row.get('id'),
                              f'effect token {tok!r} is not a uniform '
                              'engine token')
            if not re.fullmatch(r'instant|thrown|\d+[mh]',
                                row.get('duration', '')):
                rep.error('fixtures.duration', row.get('id'),
                          f"duration {row.get('duration')!r} is not "
                          'normalized')
        materials = docs['materials_loc_join'].get('materials', [])
        material_ids = {r.get('id') for r in materials}
        sheet_mat = {r['ID']: r for r in sheet_rows['SGR_Materials']}
        if len(materials) != len(sheet_mat) \
                or material_ids != set(sheet_mat):
            rep.error('fixtures.count', 'materials',
                      'materials join does not cover the sheet rows')
        for row in materials:
            if row.get('sheet_found_at') \
                    != sheet_mat.get(row.get('id'), {}).get('FoundAt'):
                rep.error('fixtures.traceability', row.get('id'),
                          'material FoundAt does not trace to sheet')
            for lid in row.get('loc_ids', []):
                if lid not in loc_ids:
                    rep.error('fixtures.reference', row.get('id'),
                              f'material maps to unknown {lid}')
        site_mats = docs['materials_loc_join'].get('site_materials', [])
        if {r.get('loc_id') for r in site_mats} != site_keys:
            rep.error('fixtures.count', 'site_materials',
                      'site materials do not cover all gate sites')
        for row in site_mats:
            if row.get('site_material') not in sites_src:
                rep.error('fixtures.reference', row.get('loc_id'),
                          'site material string not in sites.dart')
            cand = row.get('candidate_sheet_material_id')
            if cand is not None and cand not in material_ids:
                rep.error('fixtures.reference', row.get('loc_id'),
                          f'candidate material {cand} does not resolve')
        recipes = docs['crafting'].get('recipes', [])
        sheet_rcp = {r['RecipeID']: r for r in sheet_rows['SGR_Crafting']}
        if len(recipes) != len(sheet_rcp):
            rep.error('fixtures.count', 'crafting',
                      f'{len(recipes)} recipes != {len(sheet_rcp)} '
                      'sheet rows')
        gear_subset = sum(bool(r.get('gear_subset')) for r in recipes)
        if docs['crafting'].get('counts', {}).get('gear_subset') \
                != gear_subset:
            rep.error('fixtures.count', 'crafting',
                      'crafting gear_subset count disagrees with rows')
        sheet_item_ids = {r['ID'] for rows in sheet_rows.values()
                          for r in rows if 'ID' in r}
        for row in recipes:
            src = sheet_rcp.get(row.get('recipe_id'))
            if src is None or row.get('item_id') != src['ItemID'] \
                    or row.get('sheet_materials') != src['Materials']:
                rep.error('fixtures.traceability', row.get('recipe_id'),
                          'recipe does not trace to its sheet row')
            if row.get('item_id') not in sheet_item_ids:
                rep.error('fixtures.reference', row.get('recipe_id'),
                          f"item {row.get('item_id')} does not resolve "
                          'to a sheet ID')
            if row.get('base_tier') != 'E' or not row.get('tier_rule') \
                    or not row.get('station'):
                rep.error('fixtures.shape', row.get('recipe_id'),
                          'recipe lacks BaseTier E, TierRule or station')
            for mat in row.get('materials', []):
                if mat.get('id') not in material_ids \
                        or not isinstance(mat.get('qty'), int) \
                        or mat['qty'] <= 0:
                    rep.error('fixtures.reference', row.get('recipe_id'),
                              f"material {mat} does not resolve to a "
                              'sheet material with positive qty')
        relics = docs['relic_traits'].get('relics', [])
        if {r.get('loc_id') for r in relics} != site_keys:
            rep.error('fixtures.count', 'relic_traits',
                      'relic traits do not cover all gate sites')
        for row in relics:
            if row.get('relic_name') not in sites_src \
                    or row.get('site_material') not in sites_src:
                rep.error('fixtures.reference', row.get('loc_id'),
                          'relic/site-material string not in sites.dart')
            for key in row:
                if re.search(r'crp|corrupt|label|alignment', key, re.I):
                    rep.error('fixtures.relic_field', row.get('loc_id'),
                              f'relic field {key!r} is excluded pending '
                              'the provenance call')
            if not row.get('trait') or not row.get('protection_flavour'):
                rep.error('fixtures.shape', row.get('loc_id'),
                          'relic row lacks trait/protection flavour')

    # --- Aegis Accord fixture -------------------------------------------
    # test/fixtures/aegis_accord.json is provisional crime/warrant/
    # prison data for the 1.12 SOCIAL / 1.13 INTEL interfaces. It is
    # not wired into the engine; this checks that its people, gangs
    # and classes join the seed so the receiving system lands on
    # resolved references. The rename guard keeps the faction's old
    # name (Aegis Concord, renamed Accord 2026-12-30) out of shipped
    # sources; Concordia, the Mandalorian moon, is unrelated.
    for rel, src in (('assets/seed.json', _read(root, 'assets/seed.json')),
                     ('lib/core/factions.dart', doctrine_src),
                     ('lib/core/npc_catalog.dart', catalog_src),
                     ('lib/core/civic.dart', civic_src),
                     ('lib/core/story_bank.dart', bank_src),
                     ('lib/core/narrative_context.dart',
                      _read(root, 'lib/core/narrative_context.dart')),
                     ('tools/faction_gear.py', gear_src),
                     ('tools/faction_names.json',
                      _read(root, 'tools/faction_names.json'))):
        if re.search(r'\bConcord\b', src):
            rep.error('aegis.rename', rel,
                      f'{rel} still carries the old faction name '
                      f'(Concord, renamed Accord)')
    aegis_src = _read(root, 'test/fixtures/aegis_accord.json')
    if not aegis_src:
        rep.skipped.append('aegis accord fixture (absent)')
    else:
        aegis, aegis_dupes = _json_no_dupes(aegis_src)
        if aegis_dupes:
            rep.error('aegis.schema', 'aegis_accord',
                      f'fixture has duplicate keys {aegis_dupes}')
        if re.search(r'(?i)\bmagic\b|\bvader\b', aegis_src):
            rep.error('aegis.canon', 'aegis_accord',
                      'fixture breaks canon locks (the Force, never '
                      'magic; no Vader labels)')
        seed_by_id = {npc['npc_id']: npc for npc in npcs}
        classes = {row.get('class')
                   for row in aegis.get('classification', [])}
        if classes != {'Cresh', 'Besh', 'Aurek', 'Aurek-Sealed'}:
            rep.error('aegis.classification', 'classification',
                      f'custody classes {sorted(c for c in classes if c)} '
                      f'!= Cresh/Besh/Aurek/Aurek-Sealed')
        score_keys = set(aegis.get('mandate', {})
                         .get('evaluation_scores', {}))
        gangs = {g.get('id'): g for g in aegis.get('gangs', [])}
        if len(gangs) != len(aegis.get('gangs', [])):
            rep.error('aegis.gang', 'gangs', 'gang ids repeat')
        for gid, gang in gangs.items():
            for field in ('name', 'territory', 'racket',
                          'outside_channel'):
                if not str(gang.get(field, '')).strip():
                    rep.error('aegis.gang', gid,
                              f'gang {gid} has empty {field}')
            if gang.get('strength') not in range(1, 6):
                rep.error('aegis.gang', gid,
                          f'gang {gid} strength '
                          f'{gang.get("strength")!r} outside 1..5')
            for member in gang.get('members', []):
                if member not in seed_by_id:
                    rep.error('aegis.gang', gid,
                              f'gang {gid} member {member} is not '
                              f'a seed NPC')
                elif seed_by_id[member]['loc_id'] != 'LOC026':
                    rep.error('aegis.gang', gid,
                              f'gang {gid} member {member} is not '
                              f'housed at LOC026')
            caller = gang.get('shot_caller')
            if caller is not None and caller not in \
                    gang.get('members', []):
                rep.error('aegis.gang', gid,
                          f'gang {gid} shot-caller {caller} is not '
                          f'a member')
            for rel in ('rivals', 'allies'):
                for other in gang.get(rel, []):
                    if other not in gangs:
                        rep.error('aegis.gang', gid,
                                  f'gang {gid} {rel} names unknown '
                                  f'gang {other}')
            collusion = gang.get('staff_collusion')
            if collusion is not None and collusion not in seed_by_id:
                rep.error('aegis.gang', gid,
                          f'gang {gid} staff collusion {collusion} '
                          f'is not a seed NPC')
        roster = aegis.get('inmate_roster', [])
        roster_ids = [row.get('npc_id') for row in roster]
        if len(roster_ids) != len(set(roster_ids)):
            rep.error('aegis.roster', 'inmate_roster',
                      'inmate roster ids repeat')
        for row in roster:
            nid = row.get('npc_id')
            if nid not in seed_by_id:
                rep.error('aegis.roster', str(nid),
                          f'inmate {nid} is not a seed NPC')
                continue
            if seed_by_id[nid]['loc_id'] != 'LOC026':
                rep.error('aegis.roster', nid,
                          f'inmate {nid} is not housed at LOC026')
            if row.get('class') not in classes:
                rep.error('aegis.roster', nid,
                          f'inmate {nid} class {row.get("class")!r} '
                          f'is not a custody class')
            gang = gangs.get(row.get('gang'))
            if gang is None:
                rep.error('aegis.roster', nid,
                          f'inmate {nid} gang {row.get("gang")!r} '
                          f'is unknown')
            elif nid not in gang.get('members', []):
                rep.error('aegis.roster', nid,
                          f'inmate {nid} is rostered to '
                          f'{row.get("gang")} but not a member')
            if not str(row.get('crime_of_record', '')).strip():
                rep.error('aegis.roster', nid,
                          f'inmate {nid} has no crime of record')
            scores = row.get('scores', {})
            if set(scores) != score_keys:
                rep.error('aegis.roster', nid,
                          f'inmate {nid} scores {sorted(scores)} != '
                          f'evaluation scores {sorted(score_keys)}')
            for key, value in scores.items():
                if value not in range(0, 6):
                    rep.error('aegis.roster', nid,
                              f'inmate {nid} score {key}={value!r} '
                              f'outside 0..5')
        stages = [row.get('stage')
                  for row in aegis.get('warrant_lifecycle', [])]
        if stages != ['referred', 'evaluated', 'warranted',
                      'tracked', 'cornered', 'taken', 'remanded',
                      'closed']:
            rep.error('aegis.warrant', 'warrant_lifecycle',
                      f'warrant stages {stages} drifted from the '
                      f'referred-to-closed lifecycle')
        for row in aegis.get('warrant_lifecycle', []):
            owner = row.get('owner', '')
            if owner != 'assigned hunter' and owner not in seed_by_id:
                rep.error('aegis.warrant', row.get('stage', '?'),
                          f'warrant stage owner {owner!r} is not a '
                          f'seed NPC')
        for hook in aegis.get('corruption_hooks', []):
            if hook.get('who') not in seed_by_id:
                rep.error('aegis.corruption', hook.get('id', '?'),
                          f'corruption hook {hook.get("id")} who '
                          f'{hook.get("who")!r} is not a seed NPC')
            if not str(hook.get('audit_trigger', '')).strip():
                rep.error('aegis.corruption', hook.get('id', '?'),
                          f'corruption hook {hook.get("id")} has no '
                          f'audit trigger')
        prison = aegis.get('prison', {})
        if prison.get('loc_id') not in loc_ids:
            rep.error('aegis.prison', 'prison',
                      'prison loc_id is not a seed location')
        for wing in prison.get('structure', []):
            for member in wing.get('staff', []):
                if member not in seed_by_id:
                    rep.error('aegis.prison', wing.get('wing', '?'),
                              f'wing staff {member} is not a seed '
                              f'NPC')

    # --- Batch B engine-inputs fixture -----------------------------------
    # Provisional contract for docs/engine-inputs.md: anchoring tables,
    # choice pools, reason-op bands, brief v2 golden and delta format.
    # Rows are recomputed from their formulas/anchors so calibration
    # cannot silently drift from the engine constants they cite.
    inputs_src = _read(root, 'test/fixtures/engine_inputs.json')
    if not inputs_src:
        rep.skipped.append('engine inputs fixture (absent)')
    else:
        inputs, inputs_dupes = _json_no_dupes(inputs_src)
        if inputs_dupes:
            rep.error('inputs.schema', 'engine_inputs',
                      f'fixture has duplicate keys {inputs_dupes}')
        if re.search(r'(?i)\bmagic\b|\bvader\b|\bConcord\b', inputs_src):
            rep.error('inputs.canon', 'engine_inputs',
                      'fixture breaks a canon lock (Force vocabulary, '
                      'no unproven Sith label, Aegis Accord name)')
        if not _read(root, 'docs/engine-inputs.md'):
            rep.error('inputs.pair', 'docs/engine-inputs.md',
                      'engine inputs fixture needs its spec doc')
        anchoring = inputs.get('anchoring', {})
        # Foe bands: 7 ranks x 5 roles, recomputed from the formula,
        # inside duel() bounds, monotonic across ranks per role.
        foe = anchoring.get('foe_bands', {})
        formula = foe.get('formula', {})
        base_by_rank = formula.get('base_by_rank', {})
        role_mods = formula.get('role_modifiers', {})
        foe_rows = {(r.get('rank'), r.get('role')): r
                    for r in foe.get('rows', [])}
        ranks = ['E', 'D', 'C', 'B', 'A', 'S', 'EX']
        roles = ['Anchor', 'Hunter', 'Control', 'Elite', 'Guardian']
        if set(foe_rows) != {(r, role) for r in ranks for role in roles}:
            rep.error('inputs.foe_coverage', 'foe_bands',
                      'foe bands must cover every rank x role pair')
        for (rank, role), row in foe_rows.items():
            base = base_by_rank.get(rank, {})
            mod = role_mods.get(role, {})
            expect = {
                'rating': base.get('rating', 0) + mod.get('rating_delta', 0),
                'vitality': round(base.get('vitality', 0)
                                  * mod.get('vitality_multiplier', 0)),
                'attack': base.get('attack', 0) + mod.get('attack_delta', 0),
                'range': mod.get('range')}
            if any(row.get(k) != v for k, v in expect.items()):
                rep.error('inputs.foe_formula', f'{rank}/{role}',
                          f'foe row {row} != formula result {expect}')
            if not (1 <= row.get('rating', 0) <= 200
                    and 1 <= row.get('vitality', 0) <= 500
                    and 1 <= row.get('attack', 0) <= 100):
                rep.error('inputs.foe_bounds', f'{rank}/{role}',
                          'foe row outside duel() opposition bounds')
        for role in roles:
            ratings = [foe_rows.get((r, role), {}).get('rating', 0)
                       for r in ranks]
            if ratings != sorted(ratings) or len(set(ratings)) != len(ranks):
                rep.error('inputs.foe_monotonic', role,
                          f'foe ratings not strictly increasing: {ratings}')
        # Contract fees: every kind x risk, bands ordered and rising
        # with risk, inside the factions.contract fee bound.
        contract_rows = anchoring.get('contract_fees', {}).get('rows', [])
        by_kind = {}
        for row in contract_rows:
            by_kind.setdefault(row.get('kind'), {})[row.get('risk')] = row
            if not (0 <= row.get('fee_min', -1) <= row.get('fee_max', -1)
                    <= 1000000):
                rep.error('inputs.contract_band', str(row.get('kind')),
                          f'contract fee band invalid: {row}')
        for kind, risks in by_kind.items():
            if set(risks) != {'routine', 'sensitive', 'critical'}:
                rep.error('inputs.contract_coverage', str(kind),
                          'contract kind must cover all three risk terms')
                continue
            fees = [risks[r]['fee_max'] for r in
                    ('routine', 'sensitive', 'critical')]
            if fees != sorted(fees):
                rep.error('inputs.contract_monotonic', str(kind),
                          f'contract fees do not rise with risk: {fees}')
        # Crew pay: flight roles, skill bands tile 0-20, pay rises.
        crew_rows = anchoring.get('crew_pay', {}).get('rows', [])
        for role in ('pilot', 'navigator', 'engineer'):
            rows = sorted((r for r in crew_rows if r.get('role') == role),
                          key=lambda r: r.get('skill_min', 0))
            covered = [s for r in rows
                       for s in range(r.get('skill_min', 0),
                                      r.get('skill_max', -1) + 1)]
            pays = [r.get('pay_per_leg', 0) for r in rows]
            if covered != list(range(21)) or pays != sorted(pays) \
                    or not all(0 <= p <= 10000 for p in pays):
                rep.error('inputs.crew_pay', role,
                          'crew skill bands must tile 0-20 with rising '
                          f'pay inside the flight bound: {rows}')
        # Difficulty rubric: known domains/difficulties, all covered.
        rubric_rows = anchoring.get('difficulty_rubric', {}).get('rows', [])
        if {r.get('domain') for r in rubric_rows} != {
                'social', 'engineering', 'force', 'duel'} or \
                {r.get('difficulty') for r in rubric_rows} != {
                'routine', 'challenging', 'extreme'} or \
                len({r.get('tag') for r in rubric_rows}) != len(rubric_rows):
            rep.error('inputs.rubric', 'difficulty_rubric',
                      'rubric must cover all check domains and '
                      'difficulties with unique tags')
        targets = anchoring.get('difficulty_rubric', {}).get(
            'targets_existing', {})
        if targets != {'routine': 40, 'challenging': 75, 'extreme': 110}:
            rep.error('inputs.rubric_targets', 'difficulty_rubric',
                      'rubric targets drifted from progression TIER')
        # Action minutes: unique, positive, sleep is a full night.
        action_rows = anchoring.get('action_minutes', {}).get('rows', [])
        minutes_by_action = {r.get('action'): r.get('minutes')
                             for r in action_rows}
        if len(minutes_by_action) != len(action_rows) or \
                not all(type(m) is int and m > 0
                        for m in minutes_by_action.values()) or \
                minutes_by_action.get('sleep') != 480:
            rep.error('inputs.action_minutes', 'action_minutes',
                      'action minutes must be unique positive integers '
                      'with sleep at 480')
        # Choice pools: 4 domains, unique ids, minutes from the action
        # table, difficulty only on checks, templates carry {target}.
        choice = inputs.get('choice_metadata', {})
        pools = choice.get('pools', {})
        if set(pools) != {'social', 'intel', 'travel', 'gate'}:
            rep.error('inputs.choice_domains', 'choice_metadata',
                      'choice pools must cover social/intel/travel/gate')
        seen_ids = set()
        for domain, rows in pools.items():
            if len(rows) < 6:
                rep.error('inputs.choice_coverage', domain,
                          'choice pool needs at least six scaffolds')
            for row in rows:
                if row.get('id') in seen_ids \
                        or row.get('domain') != domain \
                        or row.get('minutes') != minutes_by_action.get(
                            row.get('minutes_action')) \
                        or '{target}' not in row.get('label_template', '') \
                        or (row.get('op') == 'check') != (
                            row.get('difficulty') in
                            ('routine', 'challenging', 'extreme')):
                    rep.error('inputs.choice_row', str(row.get('id')),
                              f'choice scaffold invalid: {row}')
                seen_ids.add(row.get('id'))
        # Reason ops: the nine ops, bands ordered; tier prices rise and
        # contain desk STOCK prices for registry items of that tier;
        # heal dice recomputed from the consumables fixture.
        reason = inputs.get('reason_ops', {})
        if [r.get('op') for r in reason.get('ops', [])] != [
                'buy', 'sell', 'loot', 'heal', 'rest', 'bribe', 'fine',
                'reward', 'travel-local']:
            rep.error('inputs.reason_ops', 'reason_ops',
                      'reason ops must be the nine documented ops')
        for row in reason.get('ops', []):
            if minutes_by_action.get(row.get('minutes_action')) is None:
                rep.error('inputs.reason_minutes', str(row.get('op')),
                          'reason op minutes_action not in action table')
        tier_price = reason.get('tier_price', {})
        band_max = [tier_price.get(t, [0, 0])[1] for t in 'EDCBAS']
        if band_max != sorted(band_max) or any(
                not (0 < lo <= hi) for lo, hi in tier_price.values()):
            rep.error('inputs.tier_price', 'tier_price',
                      'tier price bands must be positive and rising')
        for item_name, (price, _minimum) in stock.items():
            tier = registry.get(item_name, {}).get('tier')
            if tier and not (tier_price[tier][0] <= price
                             <= tier_price[tier][1]):
                rep.error('inputs.stock_band', item_name,
                          f'desk price {price} outside tier {tier} band '
                          f'{tier_price[tier]}')
        consumables_src = _read(root, 'test/fixtures/consumables.json')
        if consumables_src:
            consumables = json.loads(consumables_src).get('consumables', [])
            for row in reason.get('heal_dice', []):
                match = [c for c in consumables
                         if c.get('name') == row.get('item')]
                tokens = match[0].get('effect_tokens', []) if match else []
                if f"heal:{row.get('dice')}" not in tokens:
                    rep.error('inputs.heal_dice', str(row.get('item')),
                              'heal row does not match consumables '
                              'fixture effect token')
        # Brief v2 golden: equipped totals/descriptions recomputed
        # from the registry; present NPC is a seed NPC.
        brief = inputs.get('brief_v2', {})
        golden = brief.get('golden_brief', {})
        snapshot = brief.get('golden_snapshot', {})
        totals = {}
        for item in golden.get('equipped_items', []):
            reg = registry.get(item.get('name'), {})
            if reg.get('effect') != item.get('effect') \
                    or reg.get('bonus') != item.get('bonus') \
                    or reg.get('description') != item.get('description'):
                rep.error('inputs.brief_item', str(item.get('name')),
                          'golden equipped item drifted from registry')
            totals[item.get('effect')] = totals.get(item.get('effect'), 0) \
                + item.get('bonus', 0)
        # Quiet authority skill adds +6 social (progression SKILLS).
        if 'Quiet authority' in snapshot.get('skills', []):
            totals['social'] = totals.get('social', 0) + 6
        if totals != golden.get('equipped_totals'):
            rep.error('inputs.brief_totals', 'brief_v2',
                      f'golden totals {golden.get("equipped_totals")} '
                      f'!= recomputed {totals}')
        for npc in golden.get('present_npcs', []):
            if npc.get('id') not in {n['npc_id'] for n in npcs}:
                rep.error('inputs.brief_npc', str(npc.get('id')),
                          'golden present NPC is not a seed NPC')
        # Delta proposal: example ops in vocabulary, patch paths
        # allowlisted, receipt totals match the example deltas.
        delta = inputs.get('delta_proposal', {})
        vocab = set(delta.get('ops', []))
        allow = set(delta.get('patch_allowlist', []))
        forbid = set(delta.get('patch_forbidden', []))
        if allow & forbid:
            rep.error('inputs.delta_paths', 'delta_proposal',
                      'patch allowlist and forbidden list overlap')
        example = delta.get('example', {})
        credits = minutes = 0
        for op in example.get('deltas', []):
            if op.get('op') not in vocab:
                rep.error('inputs.delta_op', str(op.get('op')),
                          'delta example uses unknown op')
            if op.get('op') == 'patch-record' and \
                    f"{op.get('record')}.{op.get('path')}" not in allow:
                rep.error('inputs.delta_patch', str(op.get('path')),
                          'delta example patches a non-allowlisted path')
            if op.get('op') == 'reason-op':
                credits += op.get('credits', 0)
            if op.get('op') == 'set-clock':
                minutes += op.get('minutes', 0)
        receipt = delta.get('receipt_example', {})
        if receipt.get('credits_delta') != credits \
                or receipt.get('minutes_delta') != minutes \
                or len(receipt.get('applied', [])) != len(
                    example.get('deltas', [])):
            rep.error('inputs.delta_receipt', 'delta_proposal',
                      'receipt example does not match delta example')
        measured = delta.get('measured_size_simulation', {})
        if not (measured.get('delta_proposal_chars', 10 ** 9)
                < measured.get('whole_record_echo_chars', 0) // 10):
            rep.error('inputs.delta_size', 'delta_proposal',
                      'measured delta must be under a tenth of the echo')
        # Engine-computes rule (Nathan, 2026-12-30): inventory covers
        # every formula domain; derived-table examples recompute.
        inv_rows = inputs.get('formula_inventory', {}).get('rows', [])
        inv_domains = [r.get('domain') for r in inv_rows]
        if inv_domains != ['damage_health', 'skill_checks_difficulty',
                           'prices_fees_pay', 'travel_time_fuel',
                           'xp_progression_leveling', 'disposition_deltas',
                           'faction_standing', 'economy_market_movement',
                           'time_passage_deadlines', 'loot_rarity_rolls',
                           'crafting_yields', 'ship_crew_stats',
                           'gate_scaling', 'warrant_bounty_amounts',
                           'prison_classification_scores'] or any(
                not all(r.get(k) for k in (
                    'was_ai_computing', 'engine_owns_now_via', 'evidence',
                    'formula_table_status',
                    'ai_receives_result_band_only', 'inputs_withheld'))
                for r in inv_rows):
            rep.error('inputs.inventory', 'formula_inventory',
                      'inventory must cover all 15 domains with owner, '
                      'evidence, status, result and withheld inputs')
        derived = anchoring.get('derived_tables', {})
        travel = derived.get('travel_fuel', {})
        for ex in travel.get('examples', []):
            band = travel.get('bands_existing', {}).get(ex.get('band'), {})
            lane = travel.get('lanes_existing', {}).get(ex.get('lane'), {})
            expect = {
                'minutes': max(1, -(-band.get('base_minutes', 0)
                    * ex.get('drive', 0) * lane.get('time_pct', 0)
                    * (100 - ex.get('navigator_effective', 0)) // 30000)),
                'fuel': -(-band.get('fuel', 0) * lane.get('burn_pct', 0)
                    * (100 - ex.get('engineer_effective', 0)) // 10000),
                'paid': band.get('tariff', 0) * lane.get('fare_pct', 0)
                    // 100 + ex.get('result', {}).get('wages', 0),
                'wages': ex.get('result', {}).get('wages', 0)}
            if ex.get('result') != expect:
                rep.error('inputs.derived_travel', str(ex.get('band')),
                          f"travel example {ex.get('result')} != {expect}")
        xp = derived.get('xp_progression', {})
        n, targets_ok = 1000, True
        level_targets = {}
        for level in range(1, 51):
            level_targets[level] = n
            n = (n * 6 + 2) // 5
        for level, value in xp.get('level_targets', {}).items():
            if level_targets.get(int(level)) != value:
                targets_ok = False
        if not targets_ok or xp.get('check_xp_existing') != {
                'routine': 250, 'challenging': 750, 'extreme': 2000}:
            rep.error('inputs.derived_xp', 'xp_progression',
                      'level targets or check XP drifted from '
                      'progression.py')
        for ex in derived.get('market_movement', {}).get('examples', []):
            price = max(3, ex['base'] * (ex['index'] + 34
                        - min(60, max(0, ex['stock']))
                        + ex['damage'] * 5) // 100)
            band = ('cheap' if price * 100 <= 85 * ex['base'] else
                    'fair' if price * 100 <= 115 * ex['base'] else 'dear')
            if (price, band) != (ex.get('price'), ex.get('band')):
                rep.error('inputs.derived_market', str(ex),
                          'market quote/band example does not recompute')
        dist_w = {0: 10, 1: 5, 2: 2}
        rarity_w = {'E-C': {'common': 3, 'uncommon': 2, 'rare': 1},
                    'B-EX': {'common': 1, 'uncommon': 2, 'rare': 3}}
        for ex in derived.get('loot_rolls', {}).get('weight_examples', []):
            if ex.get('weight') != dist_w[ex['tier_distance']] * \
                    rarity_w[ex['gate_band']][ex['rarity']]:
                rep.error('inputs.derived_loot', str(ex),
                          'loot weight example breaks the pool rule')
        craft = derived.get('crafting_yields', {})
        tier_order = 'EDCBAS'
        craft_minutes = [craft.get('minutes_by_result_tier', {}).get(t, 0)
                         for t in tier_order]
        if craft_minutes != sorted(craft_minutes) or not all(craft_minutes):
            rep.error('inputs.derived_craft', 'crafting_yields',
                      'craft minutes must rise with result tier')
        for ex in craft.get('examples', []):
            weakest = min(ex['material_tiers'], key=tier_order.index)
            if (ex.get('result_tier'), ex.get('yield_qty'),
                    ex.get('minutes')) != (
                    weakest, 1,
                    craft['minutes_by_result_tier'][weakest]):
                rep.error('inputs.derived_craft', str(ex),
                          'craft example breaks weakest-link/yield/minutes')
        for ex in derived.get('ship_crew_derived', {}).get('examples', []):
            if 'fuel_capacity' in ex and (
                    ex['fuel_capacity'] != 100 + 25 * ex['tank_upgrades']
                    or ex['refuel_paid']
                    != 8 * (ex['fuel_capacity'] - ex['fuel'])):
                rep.error('inputs.derived_ship', str(ex),
                          'ship capacity/refuel example does not recompute')
            if 'repair_paid' in ex and ex['repair_paid'] != \
                    (100 - ex['hull']) * (35 - ex['engineer_effective']):
                rep.error('inputs.derived_ship', str(ex),
                          'repair price example does not recompute')
        for ex in derived.get('gate_scaling', {}).get('examples', []):
            if ex.get('target') != 32 + 6 * ex['tier'] \
                    + 3 * ex['pressure'] + (6 if ex['boss'] else 0) or \
                    ex.get('yield_day') != ex['tier'] + 1 or \
                    ex.get('yield_night') != 2 * (ex['tier'] + 1):
                rep.error('inputs.derived_gate', str(ex),
                          'gate target/yield example does not recompute')
        bounty = derived.get('bounty_prison', {})
        amounts = [bounty.get('bounty_by_class', {}).get(c, 0) for c in
                   ('Cresh', 'Besh', 'Aurek', 'Aurek-Sealed')]
        if amounts != sorted(amounts) or not all(amounts):
            rep.error('inputs.derived_bounty', 'bounty_prison',
                      'bounty must rise with custody class')
        for ex in bounty.get('examples', []):
            total = sum(ex['scores'])
            cls = ('Cresh' if total <= 9 else 'Besh' if total <= 16
                   else 'Aurek' if total <= 21 else 'Aurek-Sealed')
            if (ex.get('total'), ex.get('class'), ex.get('bounty')) != (
                    total, cls, bounty['bounty_by_class'][cls]):
                rep.error('inputs.derived_bounty', str(ex),
                          'classification/bounty example does not '
                          'recompute from Aegis bands')
        char = golden.get('character_derived', {})
        snap_char = snapshot.get('character', {})
        snap_prog = snapshot.get('progression', {})
        def _band(cur, mx, words):
            pct = cur * 100 // mx
            return pct, (words[0] if pct >= 75 else words[1]
                         if pct >= 50 else words[2] if pct >= 25
                         else words[3])
        vp, vb = _band(snap_char.get('vitality', 0),
                       snap_char.get('max_vitality', 1),
                       ('steady', 'hurt', 'badly hurt', 'critical'))
        fp, fb = _band(snap_char.get('force', 0),
                       snap_char.get('max_force', 1),
                       ('full', 'strained', 'low', 'spent'))
        if char.get('vitality', {}).get('percent') != vp or \
                char.get('vitality', {}).get('band') != vb or \
                char.get('force', {}).get('percent') != fp or \
                char.get('force', {}).get('band') != fb or \
                char.get('xp_to_next') != snap_prog.get('level_target', 0) \
                - snap_prog.get('xp', 0) or \
                'character_derived' not in brief.get('fields', []):
            rep.error('inputs.brief_derived', 'brief_v2',
                      'character-derived totals do not recompute from '
                      'the golden snapshot')

    # --- placeholders in shipped data ------------------------------------
    for rel, src in (('assets/seed.json', _read(root, 'assets/seed.json')),
                     ('lib/core/sites.dart', sites_src),
                     ('lib/core/civic.dart', civic_src),
                     ('lib/core/story_bank.dart', bank_src),
                     ('tools/faction_gear.py', gear_src),
                     ('lib/core/narrative_context.dart',
                      _read(root, 'lib/core/narrative_context.dart')),
                     ('lib/core/inhabitants.dart',
                      _read(root, 'lib/core/inhabitants.dart')),
                     ('lib/core/gate.dart',
                      _read(root, 'lib/core/gate.dart'))):
        for token in PLACEHOLDERS:
            for m in re.finditer(re.escape(token), src):
                line = src[src.rfind('\n', 0, m.start()) + 1:
                           src.find('\n', m.start())].strip()
                rep.error('placeholder',
                          f"{rel}:{line.strip(chr(39) + chr(34) + ',()')}",
                          f'{rel} contains {token}: {line}')

    return rep


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    root = Path(argv[0]) if argv else Path(__file__).resolve().parent.parent
    rep = check(root)
    for check_name, key, message in rep.errors:
        print(f'ERROR [{check_name}] {message}')
    for check_name, key, message, reason in rep.waived:
        print(f'WAIVED [{check_name}] {message} -- {reason}')
    for family in rep.skipped:
        print(f'SKIPPED {family}')
    print(f'{len(rep.errors)} error(s), {len(rep.waived)} waived')
    return 1 if rep.errors else 0


if __name__ == '__main__':
    raise SystemExit(main())
