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
            require(re.fullmatch(r'[A-Za-z0-9_./+-]+',path) and (root/path).resolve().is_relative_to(root) and (root/path).is_file(),
                    'Missing source for '+key+' '+path)
        work[key]=dict(id=key,target=target,state=state,depends=needs,outcome=outcome,files=files)
    return work


def select(work, paths):
    if not paths:
        return list(work.values())
    wanted={canonical(p) for p in paths}
    selected={}
    for key,item in work.items():
        matches=sorted(wanted.intersection(item['files']))
        via=[n for n in item['depends'] if n in selected]
        if matches or via:
            selected[key]=dict(item,matched=matches,via=via)
    return list(selected.values())


def check():
    return parse((ROOT/'ROADMAP.md').read_text(encoding='utf-8'))


def canonical(path):
    return path.replace('\\', '/').removeprefix('./').removeprefix('gamesave/SGR-Core/')


def changed_files(base):
    """Compare the checked-out merge result to its base. Preserve both sides of renames."""
    import subprocess
    require(re.fullmatch(r'[a-fA-F0-9]{40}', base), 'Provide a full base commit SHA')
    data = subprocess.check_output(['git', 'diff', '--no-renames', '--name-only', '-z',
                                    base, 'HEAD', '--'], cwd=ROOT)
    return [p.decode('utf-8', 'replace') for p in data.split(b'\0') if p]


def report(work, paths=None, prs=None, exclude=None, task=None, ready=False):
    require(task is None or task in work, 'Unknown work ID')
    if task:
        paths = work[task]['files']
    wanted = {canonical(path) for path in paths or []}
    items = select(work, paths) if paths is None or paths else []
    rows = []
    for item in items:
        unmet = [key for key in item['depends'] if work[key]['state'] != 'shipped']
        eligible = item['state'] == 'planned' and not unmet
        if ready and not eligible:
            continue
        rows.append(dict(item, waiting_on=unmet, ready=eligible))
    # Compare direct edits only. Sharing a distant downstream milestone is not a conflict.
    direct = {row['id'] for row in items if row.get('matched')}
    overlaps = []
    partial = []
    for pr in prs or []:
        number = pr['number']
        require(type(number) is int and number > 0, 'Invalid pull request number')
        if number == exclude:
            continue
        files = {canonical(f['path']) for f in pr['files']}
        if len(pr['files']) < pr.get('changedFiles', 0):
            partial.append(number)
        related = {row['id'] for row in work.values() if files.intersection(row['files'])}
        common = sorted(wanted & files)
        shared = sorted(direct & related)
        if common or shared:
            overlaps.append(dict(number=number, draft=bool(pr.get('isDraft')),
                                 files=common, work=shared))
    known = {path for row in work.values() for path in row['files']}
    return dict(version=VERSION, work=rows, overlaps=overlaps,
                compared=prs is not None, partial=partial, capped=len(prs or []) >= 100,
                unindexed=sorted(wanted - known))


def summary(data):
    lines = ['## SGR roadmap impact', '',
             '| Work | Target | State | Connection | Waiting on |',
             '| --- | --- | --- | --- | --- |']
    for row in data['work']:
        cause = ', '.join(row.get('matched', []))
        if not cause:
            cause = 'Via ' + ', '.join(row['via']) if row.get('via') else 'Plan'
        state = 'ready to start' if row['ready'] else row['state']
        lines.append(f"| {row['id']} | {row['target']} | {state} | {cause} | "
                     f"{', '.join(row['waiting_on']) or '—'} |")
    if not data['work']:
        lines.append('| No matching work | | | | |')
    lines += ['', '### Parallel work', '']
    if not data['compared']:
        lines.append('Live PR comparison unavailable. Check open and draft PRs manually.')
    elif not data['overlaps']:
        lines.append('No direct overlap in the supplied PR snapshot.')
    for item in data['overlaps']:
        # Do not echo branch names, PR titles or untrusted filenames into a job summary.
        status = 'draft' if item['draft'] else 'open'
        shared = ', '.join(item['work']) or 'outside indexed work'
        lines.append(f"- PR #{item['number']} ({status}) shares {len(item['files'])} file(s) · {shared}")
    if data['partial'] or data['capped']:
        lines.append('Comparison may be partial. Check the full file lists in GitHub.')
    lines += ['', f"{len(data['unindexed'])} changed paths outside the roadmap index. "
              'Check shared interfaces and new files manually. This report is advisory.']
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument('--files', nargs='+', help='Paths relative to the project root')
    scope.add_argument('--base', help='Compare a full base commit SHA with checked-out HEAD')
    scope.add_argument('--task', help='Inspect a work ID and shared source files')
    parser.add_argument('--ready', action='store_true', help='Only planned work with shipped prerequisites')
    parser.add_argument('--prs', type=Path, help='JSON snapshot from gh pr list')
    parser.add_argument('--exclude-pr', type=int)
    fmt = parser.add_mutually_exclusive_group()
    fmt.add_argument('--json', action='store_true')
    fmt.add_argument('--summary', action='store_true')
    args = parser.parse_args()
    paths = changed_files(args.base) if args.base else args.files
    prs = json.loads(args.prs.read_text(encoding='utf-8')) if args.prs else None
    if prs is not None:
        require(isinstance(prs, list), 'Expected a list of open PRs')
        require(paths is not None or args.task, 'Provide --base, --files or --task for comparison')
    data = report(check(), paths, prs, args.exclude_pr, args.task, args.ready)
    if args.json:
        print(json.dumps(data, indent=2))
    elif args.summary or args.prs:
        print(summary(data))
    else:
        for item in data['work']:
            why = item.get('matched') or item.get('via') or []
            print(item['id'], item['state'], item['target'], item['outcome'], ', '.join(why))
            if item['waiting_on']:
                print('  Waiting on ' + ', '.join(item['waiting_on']))
        if not data['work']:
            print('No matching work. Check open PRs and shared contracts manually.')


if __name__ == '__main__':
    main()
