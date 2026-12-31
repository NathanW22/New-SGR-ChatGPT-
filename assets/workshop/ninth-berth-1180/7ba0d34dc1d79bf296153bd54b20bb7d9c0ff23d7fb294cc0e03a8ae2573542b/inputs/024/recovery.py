"""Read-only folder diagnosis and lossless recovery into a new complete game."""
from pathlib import Path
import json
from campaign_save import PROJECTIONS, load, read, encode, require


def idle(root):
    # Both the Python directory lock and linked Play file lock are exclusive.
    lock=root/'.campaign-write.lock'
    require(not lock.exists() and not lock.is_symlink(), 'Campaign writer lock present')
    queue=root/'pending_save_flush.json'
    require(not queue.is_symlink() and (not queue.exists() or read(queue)==[]),
            'Pending campaign writes')


def projection_issues(root,snapshot):
    problems={}
    for key in PROJECTIONS:
        if key not in snapshot['records']:
            continue
        path=root/(key+'.json')
        if path.is_symlink():
            raise ValueError('Linked projection requires manual review')
        try:
            # JSON booleans and numbers must not compare equal.
            if encode(read(path))!=encode(snapshot['records'][key]):
                problems[key]='stale'
        except FileNotFoundError:
            problems[key]='missing'
        except (json.JSONDecodeError,UnicodeDecodeError,ValueError):
            problems[key]='unreadable'
    return problems


def inspect(root):
    from campaign_handoff import views
    from ui_edit import load as layout
    root=Path(root)
    idle(root)
    snap=load(root)
    issues=projection_issues(root,snap)
    ui=layout(root/'ui')
    require(ui.get('pending') is None,'UI edit pending')
    # The linked reader must agree with the snapshot on healthy saves.
    # A broken projection can prevent linked Play from opening the damaged copy.
    if not issues:
        views(root)
    idle(root)
    if load(root)['sha256']!=snap['sha256'] or layout(root/'ui')!=ui:
        raise ValueError('Campaign changed during diagnosis')
    return dict(status='repairable' if issues else 'healthy',revision=snap['revision'],
                checkpoint=snap['sha256'],turn=snap['records']['clock_state']['turn'],
                uiRevision=ui['revision'],projections=issues)


def recover(root,target):
    # Package writes canonical projections to an isolated copy and publishes
    # the full game only after a fresh read, checksum verification and UI check.
    from portable import package
    report=inspect(root)
    result=package(root,target,expected_checkpoint=report['checkpoint'])
    return dict(**result,rebuilt=report['projections'],sourceChanged=False)
