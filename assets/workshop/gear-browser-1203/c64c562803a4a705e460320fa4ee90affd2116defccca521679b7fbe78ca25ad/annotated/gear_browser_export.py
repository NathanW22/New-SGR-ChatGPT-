#!/usr/bin/env python3
"""Gear Browser generator: sheet dataset + seeded loot roll (A-024).

The third shared generator, beside the NPC/Gate generator
(tools/generate.dart, lib/core/generation.dart) and the sheet compiler
(tools/gear_import.py). Nathan's directive: "Bake that generator into
the game with the others" and "ensure this one makes it next to them".
It bakes the standalone Gear Browser dataset (every sheet row, search /
tier / sheet browsing, Roll loot) into the repo as a generated fixture
plus a deterministic seeded roll, so the browser surface is
reproducible from the pinned export instead of preserved on trust.

Inputs (pinned revision, per skills/README.md draft flow):
  test/fixtures/sheet_export.json        verbatim export of the
                                          canonical sheets
  test/fixtures/sheet_export.stamp.json  input revision + sha256 +
                                          per-sheet counts

Output:
  test/fixtures/gear_browser.v1.json     gear.browser.v1: meta
    provenance, the verbatim row dataset for every sheet in the pin
    (crafting included), a counts manifest, and loot_roll pools.

Invariants:
  * Read-only versus any save: this tool never touches a campaign,
    inventory, registry or gate loot pool. A roll is a preview draw;
    only the engine's validated scene transaction grants loot.
  * The dataset is a derivative of the pinned export, row dicts
    verbatim and in export order. The sheets stay canonical; for a new
    table version, create a new input revision, update the stamp
    deliberately, regenerate, and land the result as a reviewed data
    refresh. Counts, revision and sha256 are read from the stamp,
    never hardcoded, so regeneration survives a re-pin unchanged.
  * Loot policy matches the gate loot pools (assets/gate_loot_pools
    .json): named/legendary items are excluded from every roll pool
    (unique loot, hand-placed). Named means the sheet row carries the
    `legendary` tag, the registry convention in tools/gear_import.py.
    Crafting recipes are browsable dataset rows, never loot. Abilities and artifact samples also stay reference only.
  * The engine calculates: a roll is seed in, result out. The draw is
    a sha256 of seed/pool/tier/index over the deterministic pool
    order, never an unseeded random source, so the same seed, pool,
    tier and pin reproduce the same draw on every host. Repeats are
    allowed across --count draws, as in the original browser.

Usage:
  python3 -B tools/gear_browser_export.py            regenerate fixture
  python3 -B tools/gear_browser_export.py --check    fail if it drifts
  python3 -B tools/gear_browser_export.py --options  sheets/tiers/pools
  python3 -B tools/gear_browser_export.py --roll SEED [--tier T]
      [--pool all|SHEET] [--count N]                 seeded loot draw
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INPUT = ROOT / 'test/fixtures/sheet_export.json'
STAMP = ROOT / 'test/fixtures/sheet_export.stamp.json'
OUTPUT = ROOT / 'test/fixtures/gear_browser.v1.json'
GENERATOR = 'tools/gear_browser_export.py'
GENERATOR_VERSION = 1
GAME = 'Star Gate Runner'
SCHEMA = 'gear.browser.v1'
TIERS = ['E', 'D', 'C', 'B', 'A', 'S']
POLICY = ('Named/legendary items excluded from every roll pool '
          '(unique loot, hand-placed), as in the gate loot pools; '
          'named means the sheet row carries the legendary tag. '
          'Recipes, abilities and artifact samples are reference only.')


def load_sheets(path=INPUT):
    doc = json.loads(Path(path).read_text(encoding='utf-8'))
    return {name: [dict(zip(hdr, row)) for row in rows]
            for name, _tab, hdr, rows in doc['sheets']}


def input_stamp(input_path=INPUT, stamp_path=STAMP):
    stamp = json.loads(Path(stamp_path).read_text(encoding='utf-8'))
    digest = hashlib.sha256(Path(input_path).read_bytes()).hexdigest()
    if digest != stamp['sha256']:
        raise SystemExit(
            f'sheet export sha256 {digest} != stamp {stamp["sha256"]}; '
            'create a new input revision and update the pin deliberately')
    return stamp


def row_id(sheet, row):
    for key in ('ID', 'RecipeID'):
        if row.get(key):
            return row[key]
    for key, value in row.items():
        if key.endswith('ID') and value:
            return value
    raise ValueError(f'{sheet} row has no ID column: {row!r}')


def row_tier(row):
    return row.get('Tier') or row.get('BaseTier') or ''


def is_named(row):
    tags = [t.strip() for t in (row.get('Tags') or '').split('|')]
    if 'legendary' in tags:
        return True
    if str(row.get('Named') or '').strip().lower() in ('true', 'yes'):
        return True
    return str(row.get('Rarity') or '').strip().lower() == 'legendary'


def is_loot_sheet(sheet):
    return sheet in ('SGR_Weapons', 'SGR_Armor', 'SGR_Accessories',
            'SGR_Consumables', 'SGR_Materials', 'SGR_Mods')


def build_pools(sheets):
    """Deterministic pools in export sheet/row order.

    Returns (pools, named_excluded): pools maps 'default', each tier
    and each loot sheet to [{sheet, id}] entries; named_excluded is
    the count of named rows kept out of every pool.
    """
    default, by_tier, by_sheet = [], {t: [] for t in TIERS}, {}
    named_excluded = 0
    for sheet, rows in sheets.items():
        if not is_loot_sheet(sheet):
            continue
        by_sheet[sheet] = []
        for row in rows:
            if is_named(row):
                named_excluded += 1
                continue
            entry = {'sheet': sheet, 'id': row_id(sheet, row)}
            default.append(entry)
            by_sheet[sheet].append(entry)
            tier = row_tier(row)
            if tier in by_tier:
                by_tier[tier].append(entry)
    pools = {'default': default, 'by_tier': by_tier,
             'by_sheet': by_sheet}
    return pools, named_excluded


def build(sheets, stamp):
    counts = {name: len(rows) for name, rows in sheets.items()}
    if counts != stamp['sheets']:
        raise SystemExit(
            f'sheet counts {counts} != stamp {stamp["sheets"]}; '
            'create a new input revision and update the pin deliberately')
    pools, named_excluded = build_pools(sheets)
    return {
        'schema': SCHEMA,
        'meta': {
            'table': 'SGR Gear Browser',
            'game': GAME,
            'generator': GENERATOR,
            'generator_version': GENERATOR_VERSION,
            'status': 'fixture',
            'input': {
                'path': 'test/fixtures/sheet_export.json',
                'revision': stamp['revision'],
                'sha256': stamp['sha256'],
                'sheets': counts,
            },
            'shape': 'sheets -> verbatim row dicts in export order '
                     '(crafting included); loot_roll.pools -> '
                     'default/by_tier/by_sheet [{sheet, id}] entries '
                     'resolving into sheets',
            'policy': POLICY,
        },
        'counts': {
            'sheets': counts,
            'total_rows': sum(counts.values()),
            'loot_eligible': len(pools['default']),
            'named_excluded': named_excluded,
            'pools': {
                'default': len(pools['default']),
                'by_tier': {t: len(pools['by_tier'][t])
                            for t in TIERS},
                'by_sheet': {s: len(entries) for s, entries
                             in pools['by_sheet'].items()},
            },
        },
        'sheets': sheets,
        'loot_roll': {
            'policy': POLICY,
            'tiers': TIERS,
            'pools': pools,
        },
    }


def render(doc):
    return json.dumps(doc, indent=1, ensure_ascii=False) + '\n'


def options(doc):
    """Sheet/tier/pool listing, mirroring generate.dart --options."""
    counts = doc['counts']
    return {
        'generator': GENERATOR,
        'schema': SCHEMA,
        'input_revision': doc['meta']['input']['revision'],
        'sheets': counts['sheets'],
        'tiers': TIERS,
        'pools': {
            'default': counts['pools']['default'],
            'by_tier': counts['pools']['by_tier'],
            'by_sheet': counts['pools']['by_sheet'],
        },
        'named_excluded': counts['named_excluded'],
        'policy': POLICY,
    }


def resolve_pool(doc, pool='all', tier=None):
    """Pool entries for --pool all|SHEET and optional exact --tier."""
    pools = doc['loot_roll']['pools']
    if tier is not None and tier not in TIERS:
        raise ValueError(f'unknown tier {tier!r}; tiers are {TIERS}')
    if pool in ('all', 'default'):
        entries = pools['default']
        label = 'all'
    elif pool in pools['by_sheet']:
        entries = pools['by_sheet'][pool]
        label = pool
    else:
        aliases = {s.removeprefix('SGR_').lower(): s
                   for s in pools['by_sheet']}
        if pool.lower() not in aliases:
            raise ValueError(
                f'unknown pool {pool!r}; pools are all plus '
                f'{sorted(pools["by_sheet"])}')
        label = aliases[pool.lower()]
        entries = pools['by_sheet'][label]
    if tier is not None:
        rows = {(sheet, row_id(sheet, row)): row
                for sheet, sheet_rows in doc['sheets'].items()
                for row in sheet_rows}
        entries = [e for e in entries
                   if row_tier(rows[(e['sheet'], e['id'])]) == tier]
    if not entries:
        raise ValueError(
            f'pool {label} tier {tier} is empty at this pin')
    return label, entries


def roll(doc, seed, pool='all', tier=None, count=1):
    """Seeded draw: seed in, result out; repeats allowed."""
    if type(count) is not int or not 1 <= count <= 50:
        raise ValueError('--count must be between 1 and 50')
    label, entries = resolve_pool(doc, pool, tier)
    rows = {(sheet, row_id(sheet, row)): row
            for sheet, sheet_rows in doc['sheets'].items()
            for row in sheet_rows}
    draws = []
    for index in range(count):
        key = f'{seed}|{label}|{tier or ""}|{index}'
        pick = int(hashlib.sha256(key.encode('utf-8')).hexdigest(),
                   16) % len(entries)
        entry = entries[pick]
        row = rows[(entry['sheet'], entry['id'])]
        draws.append({
            'index': index,
            'pool_index': pick,
            'sheet': entry['sheet'],
            'id': entry['id'],
            'name': row.get('Name', ''),
            'tier': row_tier(row),
            'row': row,
        })
    return {
        'seed': seed,
        'pool': label,
        'tier': tier,
        'pool_size': len(entries),
        'input_revision': doc['meta']['input']['revision'],
        'draws': draws,
    }


def search(doc, query, pool='all', tier=None, count=10):
    """Bounded search includes reference rows, never treats them as rewards."""
    if not 1 <= count <= 50:
        raise ValueError('--count must be between 1 and 50')
    sheets = doc['sheets']
    if pool != 'all':
        names = [k for k in sheets if pool.casefold() in
                 (k.casefold(), k.removeprefix('SGR_').casefold())]
        if not names:
            raise ValueError(f'unknown sheet {pool!r}')
        sheets = {k: sheets[k] for k in names}
    ownership = json.loads((ROOT / 'test/fixtures/canon_ownership.v1.json').read_text(encoding='utf-8'))
    sealed = {i['item_id'] for i in ownership['items'] if i['acquisition']=='locked_unavailable'}
    found = []
    for sheet, entries in sheets.items():
        for row in entries:
            if row_id(sheet, row) in sealed or row.get('ItemID') in sealed:
                continue
            if tier and row_tier(row) != tier:
                continue
            if query.casefold() not in ' '.join(map(str, row.values())).casefold():
                continue
            found.append(dict(sheet=sheet, id=row_id(sheet, row), row=row,
                              rollEligible=is_loot_sheet(sheet) and not is_named(row)))
    return dict(matches=len(found), results=found[:count], previewOnly=True)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    parser = argparse.ArgumentParser(description='Inspect the gear pin. Previews grant nothing.',
                                     allow_abbrev=False)
    parser.add_argument('--preview', action='store_true', help=argparse.SUPPRESS)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--options', action='store_true')
    mode.add_argument('--roll', metavar='SEED')
    mode.add_argument('--search', metavar='TEXT')
    mode.add_argument('--check', action='store_true')
    parser.add_argument('--tier', choices=TIERS)
    parser.add_argument('--pool', default='all')
    parser.add_argument('--count', type=int, choices=range(1,51), metavar='1..50')
    args = parser.parse_args(argv)
    if args.roll is None and args.search is None and (
            args.tier or args.pool != 'all' or args.count):
        parser.error('filters need --roll or --search')
    doc = build(load_sheets(), input_stamp())
    if args.search is not None or args.roll is not None:
        try:
            if args.search is not None:
                result = search(doc, args.search, args.pool, args.tier, args.count or 10)
            else:
                result = roll(doc, args.roll, args.pool, args.tier, args.count or 1)
        except ValueError as error:
            parser.error(str(error))
        print(json.dumps(result, indent=1, ensure_ascii=False))
        return 0
    if args.options or (argv and not args.check):
        print(json.dumps(options(doc), indent=1, ensure_ascii=False))
        return 0
    if args.check:
        drift = []
        if not OUTPUT.exists() or OUTPUT.read_text(
                encoding='utf-8') != render(doc):
            drift.append('test/fixtures/gear_browser.v1.json')
        for rel in drift:
            print(f'DRIFT {rel} differs from generator output')
        print(f'{len(drift)} drifted output(s)')
        return 1 if drift else 0
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render(doc), encoding='utf-8')
    print('wrote test/fixtures/gear_browser.v1.json')
    counts = doc['counts']
    print(f"dataset {counts['total_rows']} rows across "
          f"{len(counts['sheets'])} sheets; loot pool "
          f"{counts['loot_eligible']} entries, "
          f"{counts['named_excluded']} named excluded")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

# SGR ASSET SKILL 1
# gear-browser-1203@c64c562803a4a705e460320fa4ee90affd2116defccca521679b7fbe78ca25ad
# Output SHA-256 8413ccba4565af459ea10f69679ea6b8a4f98ce83c54011ad737eec2b98b3e06
# Tool Dart 3.14.4 and Python 3
# Source status source
# How Regenerate with python3 -B tools/gear_browser_export.py then use --check. Search and roll through SGR.py gear.
# Original source. No parent asset skills.
# Provides [data] Pin-verified browser dataset. Only eligible items enter seeded previews.
# See stamp.json for settings, input order and exact source hashes.
