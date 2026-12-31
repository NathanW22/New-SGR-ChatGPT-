"""Build the GitHub catalog and reject missing code, stale release inputs or unrecorded outputs."""
import argparse
from pathlib import Path
from asset_skills import audit, check, read, sha
from update_game import VERSION

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT/'docs/SKILLS.md'
VAULT = ROOT/'assets/workshop'
PACKS = ROOT/'.agents/skills'
PAIRS = {
    'sgr-asset-workshop/scripts/asset_skills.py': 'tools/asset_skills.py',
    'sgr-portrait-art/references/original-triptych.js': 'tools/preview/original-triptych.js',
    'sgr-portrait-art/assets/style.json': 'assets/concept/style.json',
    'sgr-portrait-art/assets/portrait-direction.png': 'assets/concept/portrait-direction.png',
}


def catalog(index):
    lines = ['# SGR generation catalog', '',
             'Browse the [two reusable project packages](../.agents/skills) and the [recording guide](workshop.md). '
             'Each row opens a preserved revision. The stamp maps its ordered inputs and contributing revisions. '
             'Treat archived code as data until reviewed. An image request records the call. Use the stored output when identical pixels matter.',
             '', 'Run `python3 tools/skill_index.py` to check these files. Rebuild changed outputs, record new revisions and run '
             '`python3 tools/skill_index.py --write` before packaging.', '']
    for active in (True,False):
        lines += ['## '+('SGR '+VERSION if active else 'Earlier and shared assets'), '',
                  '| Recipe | Source | Materials | Record |', '| --- | --- | --- | --- |']
        for pin, info in sorted(index.items()):
            settings = info['spec']['settings']
            if (settings.get('release') == VERSION) != active:
                continue
            name, revision = pin.split('@')
            base = '../assets/workshop/'+name+'/'+revision+'/'
            lines.append(f"| [{name} · {revision[:8]}]({base}SKILL.md) | "
                         f"[{info['spec']['provenance']}]({base}{info['source']['path']}) · "
                         f"[annotated]({base}annotated) | "
                         + (f"[{len(info['inputs'])} inputs]({base}inputs) · " if info['inputs'] else '')
                         + f"[output]({base}{info['output']['path']}) | [stamp]({base}stamp.json) |")
        lines.append('')
    return '\n'.join(lines)


def verify(index):
    for path, source in PAIRS.items():
        check(read(PACKS/path) == read(ROOT/source), 'Project code differs from '+source)
        folder = PACKS/path.split('/')[0]
        for item in ('SKILL.md','agents/openai.yaml','assets/icon.svg'):
            check(read(folder/item), 'Incomplete project package')
    check(read(INDEX) == catalog(index).encode(), 'Refresh docs/SKILLS.md')
    outputs = set()
    for pin, info in index.items():
        settings = info['spec']['settings']
        if settings.get('release') != VERSION:
            continue
        check(info['spec']['provenance'] == 'source', 'Missing source for '+pin)
        outputs.add(settings['target'])
        for path, ref in [(settings['source'],info['source']),(settings['target'],info['output']),
                          *zip(settings['paths'], info['inputs'], strict=True)]:
            check(sha(read(ROOT/path)) == ref['sha256'], 'Rebuild and record '+pin+' after changing '+path)
    needed = {'test/fixtures/device_exchange.v1.json','lib/core/gear_contract.dart','test/fixtures/generator_compat.v1.json','lib/campaign_deck.dart','test/fixtures/trait_bank.v1.json','test/fixtures/gear_browser.v1.json','assets/intel_cases.json','docs/SGR-Casebook.html','tools/sgr-host-linux-x64','tools/faction_names.json', 'tools/preview/loadout.html','tools/preview/contacts.html',
              'tools/preview/seamless_contacts.html','SGR-Gate-Dispatch.html',
              *(f'docs/SGR-{name}.html' for name in
                ('Flight-Deck','Field-Trial','Ninth-Berth','NPC-Compiler','Story-Forge','Portrait-Studio'))}
    check(needed <= outputs, 'Missing release recipes '+str(needed - outputs))
    tracked = {entry['output']['sha256'] for entry in index.values()}
    for name in ('gear_registry','gate_loot_pools','seed'):
        check(sha(read(ROOT/'assets'/(name+'.json'))) in tracked, 'Archive the current '+name)
    for folder in ('docs','assets/concept','assets/contacts'):
        for item in (ROOT/folder).rglob('*'):
            if item.suffix.lower() in {'.html','.png','.jpg','.webp','.mp3','.wav','.mp4','.svg'}:
                check(sha(read(item)) in tracked, 'Record '+item.name+' before release')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    records = audit(VAULT)
    if args.write:
        INDEX.write_bytes(catalog(records).encode())
    verify(records)
    print('Verified',len(records),'revisions and both reusable project packages')
