"""Draft a new item from an approved SGR template, then preserve this invocation."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
from asset_skills import audit, check, dump, pair, path_for, read, record
from progression import GEAR
from skill_index import VAULT, verify

EXAMPLES = ROOT/'skills/examples'


def draft(brief, index):
    required = {'template','name','id','description','lore'}
    check(set(brief)==required and all(isinstance(x,str) and x.strip()==x and x for x in brief.values()),
          'Supply all five nonempty fields without extra whitespace')
    def table(name):
        pin, = [key for key,info in index.items() if key.startswith(name+'@')]
        ref = index[pin]['output']
        return pin,json.loads(read(path_for(VAULT,pin)/ref['path']))

    gear_pin, registry = table('gear-registry-181')
    loot_pin, drops = table('gate-loot-pools-181')
    gear, template = registry['gear'], brief['template']
    check(template in gear, 'Choose a registered template')
    check(not gear[template]['named'], 'Never clone a named item')
    names = set(gear) | set(GEAR)
    ids = {entry['id'] for entry in gear.values()}
    ids.update(entry['id'] for entry in registry['meta']['dropped_duplicates'])
    check(brief['id'].casefold() not in {k.casefold() for k in ids},'Duplicate ID')
    check(brief['name'].casefold() not in {k.casefold() for k in names},'Duplicate name')
    row = dict(gear[template],id=brief['id'],description=brief['description'],lore=brief['lore'])
    placements = [dict(rank=rank,role=role,weight=e['weight'])
                  for rank,roles in drops['pools'].items() for role,pool in roles.items()
                  for e in pool if e['name']==template]
    result = dict(status='draft',gear={brief['name']:row},proposed_placements=placements)
    # Both tables supply data. Declare one combined input role and preserve the second
    # as an ordered input with its full upstream pin for independent verification.
    spec = dict(name='gear-variant',kind='data',tool='Python 3.11+',provenance='source',
                roles={'data':'Template-compatible item and proposed Gate placements.'},
                method='Run python3 -B skills/gear_variant.py BRIEF --out NEW_DIRECTORY from the reviewed project.',
                settings=dict(loot_revision=loot_pin,loot_use='Copy the exact existing rank, role and weight of the template.'),
                uses=[dict(skill=gear_pin,role='data',how='Keep all mechanics from the selected unnamed entry.')])
    return result, spec, path_for(VAULT,loot_pin)/index[loot_pin]['output']['path']


def generate(brief_path, out):
    index = audit(VAULT)
    verify(index)
    result, spec, pool_file = draft(json.loads(read(brief_path)), index)
    pin = record(out,spec,('item.json',dump(result)),pair(__file__),
                 [pair(brief_path),pair(pool_file)])
    audit(VAULT,out)
    return pin


def verify_example():
    records = audit(VAULT,EXAMPLES)
    with tempfile.TemporaryDirectory() as tmp:
        pin = generate(ROOT/'skills/brief.json',Path(tmp))
        check(pin in records and path_for(EXAMPLES,pin).exists(), 'Example is stale. Record the new revision.')
    print('Verified',len(records),'records including the reproducible gear example')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('brief',type=Path,nargs='?')
    parser.add_argument('--out',type=Path)
    parser.add_argument('--verify',action='store_true')
    args=parser.parse_args()
    if args.verify:
        verify_example()
    elif args.brief and args.out:
        print(generate(args.brief,args.out))
    else:
        parser.error('Use --verify or provide BRIEF --out DIRECTORY')

# SGR ASSET SKILL 1
# gear-variant@0ed47e2c4d9b8c3185fc5fc7be4c367982bc9c647cba2e0516a0edb418c721d1
# Output SHA-256 587891dd3d0a4ccb8c2c1d57d630d6ff4b4f8cff0b5486a9673537e2f4aa1b0a
# Tool Python 3.11+
# Source status source
# How Run python3 -B skills/gear_variant.py BRIEF --out NEW_DIRECTORY from the reviewed project.
# Use gear-registry-181@7121f6386ce55c41340f7043fb3543de61fabe710fd4f69203ffb0808f4437ea [data] Keep all mechanics from the selected unnamed entry.
# Provides [data] Template-compatible item and proposed Gate placements.
# See stamp.json for settings, input order and exact source hashes.
