"""Read the single development roadmap and find work sharing a file or dependency."""
import argparse
import json
import re
from pathlib import Path
from update_game import VERSION, require

ROOT = Path(__file__).resolve().parents[1]
STATES = {'proposed', 'planned', 'active', 'blocked', 'shipped'}


def version(value):
    require(re.fullmatch(r'\d+\.\d+\.\d+', value), 'Invalid target '+value)
    return tuple(map(int, value.split('.')))


def parse(text, root=ROOT):
    require('**Baseline '+VERSION+'**' in text, 'Refresh ROADMAP.md for '+VERSION)
    queue = text.partition('## Work queue\n')[2].partition('\n## ')[0]
    rows = [line for line in queue.splitlines() if line.startswith('|')]
    require(len(rows)>2 and rows[0].startswith('| ID | Target |'), 'Missing roadmap table')
    work = {}
    for line in rows[2:]:
        cells = [cell.strip() for cell in line.strip('|').split('|')]
        require(len(cells)==6 and all(cells), 'Expected six columns in '+line)
        key, target, state, links, outcome, source = cells
        require(re.fullmatch('SGR-[A-Z0-9-]+',key) and key not in work, 'Invalid or duplicate ID '+key)
        require(state in STATES, 'Unknown state for '+key)
        require('- **'+key+'** — ' in text, 'Missing acceptance check for '+key)
        needs = [] if links=='-' else [s.strip() for s in links.split(',')]
        require(len(needs)==len(set(needs)) and all(n in work for n in needs),
                'List distinct dependencies before '+key)
        if target!='later':
            when=version(target)
            require(all(work[n]['target']!='later' and version(work[n]['target'])<=when for n in needs),
                    'Dependency scheduled after '+key)
        if state=='shipped':
            require(target!='later' and version(target)<=version(VERSION)
                    and all(work[n]['state']=='shipped' for n in needs), 'Premature shipping claim '+key)
        files=[p.strip() for p in source.split(',')]
        for path in files:
            require((root/path).resolve().is_relative_to(root) and (root/path).is_file(),
                    'Missing source for '+key+' '+path)
        work[key]=dict(id=key,target=target,state=state,depends=needs,outcome=outcome,files=files)
    return work


def select(work, paths):
    if not paths:
        return list(work.values())
    wanted={p.replace('\\','/').removeprefix('./').removeprefix('gamesave/SGR-Core/') for p in paths}
    selected={}
    for key,item in work.items():
        matches=sorted(wanted.intersection(item['files']))
        via=[n for n in item['depends'] if n in selected]
        if matches or via:
            selected[key]=dict(item,matched=matches,via=via)
    return list(selected.values())


def check():
    return parse((ROOT/'ROADMAP.md').read_text(encoding='utf-8'))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--files',nargs='+',help='Paths relative to the project root')
    parser.add_argument('--json',action='store_true')
    args=parser.parse_args()
    items=select(check(),args.files)
    if args.json:
        print(json.dumps(dict(version=VERSION,work=items),indent=2))
    else:
        for item in items:
            why=item.get('matched') or item.get('via') or []
            print(item['id'],item['state'],item['target'],item['outcome'],', '.join(why))
        if not items:
            print('No indexed matches. Check open PRs and shared contracts manually.')
