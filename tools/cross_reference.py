"""Cross-reference validator for shipped SGR data.

One read-only checker over the tables every system joins against:
seed NPCs/locations, faction catalog/doctrine/names, gate sites, civic
polities, faction gear, the generated gear registry and gate loot
pools, generic STOCK, faction kits, crate themes/skills/beats
vocabularies, and the
story bank (including environment() inference and actor bridges),
gear-import provenance and the sheet conversion fixtures,
gate variety pools, location lore depth, and narrator flavour cards. It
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
WAIVERS = {
    ('seed.species', 'ARC-SV'): 'Arc rival; species deliberately unstated.',
    ('seed.species', 'ARC-ZV'): 'Arc seer; species deliberately unstated.',
    ('seed.species', 'ARC-DV'): 'Arc adversary; species deliberately unstated.',
    ('story.place', 'Corellia'):
        'Used by story cases and faction homes; has no LOC ID yet.',
    ('story.place', 'Outer Rim'): 'Region label, not a seed location.',
    ('story.place', 'Forgotten moon'): 'Deliberately unlisted place.',
    ('story.place', 'Gate perimeter'): 'Generic gate approach, not a LOC.',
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
        voice = npc['dialogue_voice'].strip()
        if not voice or voice == '-':
            rep.error('seed.voice', nid, f'{nid} has no dialogue_voice')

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
        if not isinstance(value, int) or value <= 0:
            rep.error('skills.value', name,
                      f'skill {name} value {value!r} not positive')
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
                if head not in loc_names:
                    rep.error('story.place', head,
                              f'case {key} place {head!r} is not a seed '
                              f'location')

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
                      'site materials do not cover the 26 gate sites')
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
                      'relic traits do not cover the 26 gate sites')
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
