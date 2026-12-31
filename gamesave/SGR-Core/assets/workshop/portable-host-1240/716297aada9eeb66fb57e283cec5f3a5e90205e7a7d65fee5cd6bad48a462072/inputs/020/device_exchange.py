"""Device exchange v1. Never publish a new game over the current save."""
import json
import os
from pathlib import Path
import subprocess
import tempfile

from campaign_save import load, require
from campaign_handoff import resume
from local_host import command
from ui_edit import load as ui_state


def host(*args):
    result = subprocess.run([*command('exchange'), *map(str, args)],
                            capture_output=True, encoding='utf-8')
    require(result.returncode == 0, 'Exchange rejected. Check file integrity, access and pending edits.')
    return json.loads(result.stdout)


def fresh(save, path, suffix):
    path = path.absolute()
    require(path.suffix.lower() == suffix and path.parent.is_dir()
            and not path.is_symlink() and not path.exists()
            and save.resolve() not in path.resolve().parents,
            'Choose a new output file outside the campaign.')
    return path


def exchange(save, mode, source, output=None):
    """The source game stays usable for rollback. Only an explicit receive can publish."""
    from asset_bridge import campaign_assets
    from portable import package
    require(mode in ('send', 'compare', 'receive') and (mode == 'receive') == (output is not None),
            'Choose send, compare or receive with a new game ZIP.')
    source = Path(source)
    target = (fresh(save, source, '.sgrsave') if mode == 'send' else
              fresh(save, Path(output), '.zip') if output is not None else None)
    if mode != 'send':
        require(not source.is_symlink() and source.is_file(), 'Choose a readable local transfer.')
    before = resume(save)
    ui = ui_state(save/'ui')
    require(not before['edit_pending'], 'Finish UI edits before exchanging saves.')
    with tempfile.TemporaryDirectory(dir=target.parent if target else None) as tmp:
        work = Path(tmp)
        if mode == 'send':
            staged = work/'send.sgrsave'
            report = host('send', save, staged)
            check = work/'check'
            check.mkdir()
            require(host('compare', save, staged, check)['status'] == 'unchanged'
                    and load(check) == load(save), 'Transfer verification failed.')
            report['checkpoint'] = before['checkpoint']
        else:
            folder = work/'incoming'
            folder.mkdir()
            report = host('compare', save, source, folder)
            require(report['local']['checkpoint'] == before['checkpoint']
                    and load(folder)['sha256'] == report['incoming']['checkpoint'],
                    'Recheck both checkpoints before importing.')
            if mode == 'compare' or report['status'] != 'accept':
                return report
            # Preserve the original audited art recipes without accepting code from a device.
            for name, data in campaign_assets(save):
                path = folder/name
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open('xb') as dest:
                    dest.write(data)
            staged = work/'continued.zip'
            package(folder, staged, expected_checkpoint=report['incoming']['checkpoint'],
                    installation=save)
        require(resume(save) == before and ui_state(save/'ui') == ui
                and not (save/'.campaign-write.lock').exists(),
                'Source changed during exchange. Compare again.')
        os.link(staged, target)
        return dict(report, output=str(target))

