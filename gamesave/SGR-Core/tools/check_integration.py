"""Read-only checks on the actual combined Git tree before merging an SGR update."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
from asset_skills import audit
from backfill import verify_preserved
from campaign_save import load, read, require
from package_release import DIRS, ROOT_FILES
from skill_index import ROOT, VAULT, verify
from update_game import VERSION, MANIFEST


def prior(base, path):
    require(re.fullmatch(r'[0-9a-f]{40}', base), 'Use the full reviewed base commit')
    return subprocess.check_output(['git','show',base+':'+path],cwd=ROOT)


def continuity(previous, current):
    """A maintenance update can backfill confirmed facts without spending a turn."""
    require(previous['revision'] == current['revision'] and previous['actions'] == current['actions'],
            'Merge changed committed actions')
    verify_preserved(previous['records'], current['records'])


def inspect_tree(base=None):
    from roadmap import check
    check()
    from capabilities import verify as verify_engine
    assessment=verify_engine(json.loads(prior(base,MANIFEST)) if base else None)
    print('Engine review',len(assessment['systems']),'areas,',len(assessment['reviewed']),'changed inputs')
    verify(audit(VAULT))
    manifest = read(ROOT/MANIFEST)
    require(manifest['version'] == VERSION, 'Stale release manifest')
    expected = manifest['files']
    tracked = subprocess.check_output(['git','ls-files','-z'], cwd=ROOT).decode().split('\0')
    included = {p for p in tracked if p and (p in ROOT_FILES or p.split('/')[0] in DIRS)}
    require(included == set(expected), 'Rebuild the release to include every tracked engine change')
    save = ROOT/'gamesave'
    core = save/'SGR-Core'
    require(read(core/MANIFEST) == manifest, 'Installed core has a different manifest')
    for name, digest in expected.items():
        for folder in (ROOT,core):
            p = folder/name
            require(not p.is_symlink() and p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==digest,
                    'Unpackaged or incompatible change to '+name)
    snapshot = load(save)
    require(read(save/'pending_save_flush.json') == [], 'Pending save writes')
    for name, data in snapshot['records'].items():
        require(read(save/(name+'.json')) == data, 'Stale projection for '+name)
    require(read(save/'SGR-RESUME.json')['version'] == VERSION, 'Wrong save version')
    if base:
        previous = json.loads(prior(base,'gamesave/campaign_state.json'))
        continuity(previous,snapshot)
        require(prior(base,'gamesave/ui/ui_state.json') == (save/'ui/ui_state.json').read_bytes(),
                'Saved UI changed during a maintenance merge')
        earlier = json.loads(prior(base,MANIFEST))
        for name, digest in earlier['files'].items():
            if name.startswith(('assets/workshop/','docs/engine/')):
                require(expected.get(name)==digest,'Archived recipe lost or rewritten')
    print('SGR',VERSION,'verified packaged source, archived assets and campaign projections')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--base',help='Full main commit SHA for a maintenance PR')
    from release_check import event_base
    import os
    supplied=parser.parse_args().base
    observed=event_base(os.environ)
    require(not observed or not supplied or supplied==observed,'CI base mismatch')
    inspect_tree(observed or supplied)
