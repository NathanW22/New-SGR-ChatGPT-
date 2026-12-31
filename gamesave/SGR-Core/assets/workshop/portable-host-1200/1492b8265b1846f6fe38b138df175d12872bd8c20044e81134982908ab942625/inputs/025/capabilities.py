"""Per-release engine review. Never extrapolate a capability from a file name."""
import argparse
import hashlib
import json
from pathlib import Path
from update_game import VERSION, require

ROOT=Path(__file__).resolve().parents[1]
REVIEW=ROOT/'docs'/'engine'/(VERSION+'.json')
DECISIONS={'reuse','extend','add','defer','narrative'}
HOSTS={'portable','linked','sandbox','offline','development'}


def tracked(path):
    if path in ('tools/preview/contacts-pins.json','tools/preview/loadout-pin.json'):
        return False  # These are generated after the review is packaged as a recipe input.
    p=Path(path)
    return (p.parts[0] in ('lib','tools','skills') and not p.name.startswith('test_') and
            p.suffix in {'.dart','.py','.html','.js','.json'}) or (
        p.parent==Path('assets') and p.suffix=='.json') or path in ('pubspec.yaml','pubspec.lock')


def inventory():
    files=['pubspec.yaml','pubspec.lock']
    for base in ('lib','tools','skills','assets'):
        candidates=(ROOT/base).glob('*.json') if base=='assets' else (ROOT/base).rglob('*')
        files.extend(p.relative_to(ROOT).as_posix() for p in candidates if p.is_file())
    return {p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in sorted(files) if tracked(p)}


def delta(base,current):
    old={k:v for k,v in base['files'].items() if tracked(k)}
    return sorted(k for k in old.keys()|current.keys() if old.get(k)!=current.get(k))


def check(data, current, base=None):
    from roadmap import check as roadmap
    work=roadmap()
    require(data['version']==VERSION and data['systems'],'Missing current engine review')
    require(data['sources']==current,'Engine changed after review. Reassess and seal the new sources.')
    covered=set()
    for name,area in data['systems'].items():
        require(area['decision'] in DECISIONS and area['hosts'] and set(area['hosts'])<=HOSTS,
                'Unknown ownership or host for '+name)
        for k in ('engine','writer','gap','reason','proof','next'):
            require(isinstance(area.get(k),str) and len(area[k].strip())>=14 and
                    not area[k].lower().startswith(('todo','pending','tbd')), 'Incomplete '+name+' '+k)
        require(area['roadmap'] in work,'Untracked follow-up for '+name)
        require(area['tests'] and area['owners'],'Supply code and tests for '+name)
        for path in area['owners']+area['tests']:
            p=(ROOT/path).resolve()
            require(p.is_relative_to(ROOT) and p.is_file(),'Missing evidence '+path)
        require(all(p in current for p in area['owners']),'Unknown owning code for '+name)
        require(all((p.startswith('tools/test_') and p.endswith('.py')) or
                    (p.startswith('test/') and p.endswith('_test.dart')) for p in area['tests']),
                'Expected executable regression tests for '+name)
        covered.update(area['changes'])
    require(covered==set(data['reviewed']),'Changed sources without an assessment')
    if base is not None:
        require(data['base']==base['version'] and data['base']!=VERSION,'Review this release against current main')
        changed=delta(base,current)
        require(data['reviewed']==changed,'Refresh engine scope against main: '+str(sorted(set(changed)^covered)))
    return data


def read():
    return json.loads(REVIEW.read_text())


def verify(base=None):
    return check(read(),inventory(),base)


def describe(system=None):
    data=verify()
    require(system is None or system in data['systems'],'Unknown area. Run capabilities for the list.')
    if system is not None:
        return dict(version=VERSION,system=system,**data['systems'][system])
    return dict(version=VERSION,systems={
        k:{f:v[f] for f in ('decision','hosts','engine','writer','gap','roadmap')}
        for k,v in data['systems'].items()})


def main():
    parser=argparse.ArgumentParser()
    group=parser.add_mutually_exclusive_group()
    group.add_argument('--plan',type=Path,metavar='BASE_MANIFEST')
    group.add_argument('--seal',type=Path,metavar='BASE_MANIFEST')
    group.add_argument('--area')
    args=parser.parse_args()
    if args.plan or args.seal:
        base=json.loads((args.plan or args.seal).read_bytes())
        current=inventory()
        changed=delta(base,current)
        if args.plan:
            from roadmap import check as roadmap,select
            print(json.dumps(dict(base=base['version'],version=VERSION,changed=changed,
                impacted=[row['id'] for row in select(roadmap(),changed)]),indent=2))
            return
        data=read()
        data.update(sources=current,reviewed=changed)
        check(data,current,base)
        REVIEW.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(describe(args.area),indent=2))


if __name__=='__main__':
    main()
