"""Verify the exact tested tree, merge parents and release queue. Read-only."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess

from update_game import require

ROOT=Path(__file__).resolve().parents[1]


def git(*args):
    return subprocess.check_output(['git',*args],cwd=ROOT,text=True).strip()


def verify_merge(before,head,parents,actual_tree,reviewed_tree):
    require(len(parents)==2 and parents==[before,head],
            'Merge parents changed. Refresh main and the proposed head, then rerun the combined checks.')
    require(actual_tree==reviewed_tree,
            'The merged files differ from the reviewed proposal. Integrate main into the branch and retest.')


def merge_info(commit):
    # Use raw commit headers so shallow CI checkouts retain their actual parents.
    headers=git('cat-file','-p',commit).split('\n\n',1)[0].splitlines()
    return [line.split()[1] for line in headers if line.startswith('parent ')]


def event_base(env):
    event=env.get('GITHUB_EVENT_NAME')
    main_push=event=='push' and env.get('GITHUB_REF')=='refs/heads/main'
    if not main_push and event!='pull_request':
        return
    data=json.loads(Path(env['GITHUB_EVENT_PATH']).read_bytes())
    commit=git('rev-parse','HEAD')
    require(commit==env['GITHUB_SHA'],'Checkout differs from workflow commit')
    parents=merge_info(commit)
    if main_push:
        require(data['after']==commit and len(parents)==2,
                'Expected one verified merge into main. Review the published commit.')
        before,head=data['before'],parents[1]
    else:
        pr=data['pull_request']
        require(pr['base']['ref']=='main','Target main for a release')
        before,head=pr['base']['sha'],pr['head']['sha']
    verify_merge(before,head,parents,git('rev-parse','HEAD^{tree}'),git('rev-parse',head+'^{tree}'))
    print('Verified integration',before,head,commit)
    return before


def closeout(base,reviewed,merged):
    """For maintainers using a local checkout with GitHub CLI access."""
    for sha in (base,reviewed,merged):
        require(re.fullmatch('[0-9a-f]{40}',sha),'Provide each full commit ID')
    require(git('rev-parse','HEAD')==merged,'Check out the published merge')
    verify_merge(base,reviewed,merge_info(merged),git('rev-parse',merged+'^{tree}'),
                 git('rev-parse',reviewed+'^{tree}'))
    def api(endpoint):
        return json.loads(subprocess.check_output(['gh','api','repos/{owner}/{repo}/'+endpoint],cwd=ROOT))
    for sha,event in [(reviewed,'pull_request'),(merged,'push')]:
        runs=api('actions/workflows/check.yml/runs?event='+event+'&head_sha='+sha)['workflow_runs']
        require(runs and runs[0]['head_sha']==sha and runs[0]['conclusion']=='success',
                'Missing or unsuccessful checks for '+sha)
    # Only an empty first page can certify an empty queue, regardless of page count.
    pending=api('pulls?state=open&per_page=100')
    require(not pending,'Continue the PR queue '+str([p['number'] for p in pending]))
    require(api('branches/main')['commit']['sha']==merged,'Main moved during verification')
    print('Verified main, both check runs and an empty PR queue',merged)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('base')
    parser.add_argument('reviewed')
    parser.add_argument('merged')
    args=parser.parse_args()
    closeout(args.base,args.reviewed,args.merged)
