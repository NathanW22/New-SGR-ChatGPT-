"""Read-only resume cards and verified, portable campaign exports."""
import argparse
import os
import tempfile
import zipfile
from pathlib import Path
from campaign_save import load, locked, encode, read, require, PROJECTIONS, SNAPSHOT
from world_sim import public_reports
from progression import summary
from flight import ship_view
from factions import public as faction_summary
from ui_edit import load as load_ui


def visible(event):
    return isinstance(event,dict) and event.get('private') is not True and event.get('hidden') is not True and event.get('known') is not False and event.get('visibility','public') in ('public','player')


def resume(root):
    snap = load(root)
    data = snap['records']
    pc,scene = data['character'],data['context_pack']
    events = [e for e in data['history']['events'] if visible(e)]
    ui = load_ui(root/'ui') if (root/'ui/ui_state.json').exists() else {}
    from decision import plan
    actions = plan(snap)
    prose = scene.get('prose')
    if scene.get('prose_turn',scene['turn'])!=scene['turn'] or not isinstance(prose,str) or not prose.strip():
        prose = next((e['event'] for e in reversed(events) if isinstance(e.get('event'),str) and e['event'].strip()),scene['loc'])
    return {
        'revision':snap['revision'], 'checkpoint':snap['sha256'],
        'clock':{k:data['clock_state'].get(k) for k in ('day','turn','local_time','o66')},
        'location':scene['loc'], 'chapter':scene.get('chapter'),
        'character':{k:pc.get(k) for k in ('name','vitality','max_vitality','force','max_force','credits','alive')},
        'prose':prose,'objective':scene.get('objective') or scene.get('chapter') or scene['loc'],
        'ship':ship_view(data),'progression':summary(data),'factions':faction_summary(data),
        'reports':public_reports(data.get('world_sim',{})),
        'choices':actions['choices'],'options':actions['options'],'priorities':actions['priorities'],
        'custom_input':actions['custom_input'] and ui.get('layout',{}).get('actions',{}).get('custom_input',True),
        'ui_revision':ui.get('revision'),'edit_pending':ui.get('pending') is not None,
        'action_pending':scene.get('pending_action') is not None,
        'gate':{k:data['gate_run'][k] for k in ('active','current_room','rooms_total') if k in data['gate_run']}
    }


def export(root, target):
    """Exclude executable core, provider files and unrelated material by design."""
    root=root.resolve()
    target=target.resolve()
    require(root not in target.parents and not target.exists(),'Choose a new output path outside the campaign')
    def work():
        snap=load(root)
        pending=root/'pending_save_flush.json'
        require(not pending.exists() or read(pending)==[], 'Pending campaign writes')
        require(not (root/'ui').is_symlink() and not (root/'appearance').is_symlink(),'Linked save directory')
        keep={SNAPSHOT:encode(snap),'pending_save_flush.json':encode([])}
        records=snap['records']
        for key in PROJECTIONS:
            if key in records:
                keep[key+'.json']=encode(records[key])
        for name in ('campaign_previous.json','ui/ui_state.json'):
            f=root/name
            if f.exists():
                require(f.is_file() and not f.is_symlink(),'Invalid export file')
                keep[name]=f.read_bytes()
        assets=root/'appearance/assets'
        require(not assets.is_symlink(),'Linked assets')
        if assets.is_dir():
            from hashlib import sha256
            for art in assets.glob('*.png'):
                meta=art.with_suffix('.json')
                require(not art.is_symlink() and not meta.is_symlink(),'Linked portrait')
                info=read(meta)
                artwork=art.read_bytes()
                require(info['fingerprint']==art.stem and info['sha256']==sha256(artwork).hexdigest(),'Invalid portrait cache')
                keep['appearance/assets/'+art.name]=artwork
                keep['appearance/assets/'+meta.name]=encode(info)
        from asset_bridge import campaign_assets
        keep.update(campaign_assets(root))
        with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
            archive=Path(tmp)/'campaign.zip'
            with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED) as z:
                for key,content in keep.items():
                    z.writestr('gamesave/'+key,content)
            with zipfile.ZipFile(archive) as z:
                require(z.testzip() is None,'Export verification failed')
                check=Path(tmp)/'check'
                z.extractall(check)
                result=resume(check/'gamesave')
                require(result==resume(root),'Campaign changed during export')
            os.link(archive,target)
        return {'export':str(target),'revision':snap['revision'],'files':len(keep),'sha256':snap['sha256']}
    return locked(root,work)


def views(root, name=None):
    """Compare the linked engine's read with the portable resume before showing a view."""
    import json
    import subprocess
    from local_host import command
    card=resume(root)
    native=json.loads(subprocess.check_output(command('campaign_check')+[str(root),'--views']))
    expected=dict(revision=card['revision'],sha256=card['checkpoint'],layoutRevision=card['ui_revision'],
                  scene=dict(prose=card['prose'],objective=card['objective'],
                             locationId=card['location'],choices=card['choices']))
    panels=native.pop('views')
    if native!=expected:
        raise ValueError('Host reads differ. Reopen the current checkpoint before continuing.')
    if name is not None:
        name=name.lower().lstrip('/')
        if name not in panels:
            raise ValueError('Choose intel, galaxy, missions, ship or history')
        panels={name:panels[name]}
    return dict(revision=card['revision'],checkpoint=card['checkpoint'],views=panels)


def restore(source,target):
    """Validate an exact snapshot exchange in isolation. Never import an installed engine."""
    import stat
    from hashlib import sha256
    target=target.absolute()
    if target.is_symlink() or target.exists():
        raise FileExistsError(target)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        base=Path(tmp)
        folder=base/'gamesave'
        hashes={}
        with zipfile.ZipFile(source) as archive:
            infos=archive.infolist()
            if len(infos)>10000 or sum(i.file_size for i in infos)>512*1024*1024:
                raise ValueError('Snapshot exceeds exchange limits')
            for info in infos:
                name=info.filename
                parts=name.split('/')
                if (len(parts)<2 or parts[0]!='gamesave' or name in hashes or
                    any(p in ('','.','..') or ':' in p or chr(92) in p for p in parts) or
                    name!=info.orig_filename or stat.S_IFMT(info.external_attr>>16) not in (0,stat.S_IFREG)):
                    raise ValueError('Invalid exchange member')
                path=base.joinpath(*parts)
                path.parent.mkdir(parents=True,exist_ok=True)
                data=archive.read(info)
                with path.open('xb') as output:
                    output.write(data)
                hashes[name]=sha256(data).digest()
        if not (folder/SNAPSHOT).is_file() or resume(folder)['edit_pending']:
            raise ValueError('Use a completed snapshot exchange')
        # Canonical re-export checks projections, observed artwork and generation provenance.
        rebuilt=base/'repacked.zip'
        receipt=export(folder,rebuilt)
        with zipfile.ZipFile(rebuilt) as archive:
            if hashes!={n:sha256(archive.read(n)).digest() for n in archive.namelist()}:
                raise ValueError('Unexpected file or incompatible campaign projection')
        result=views(folder)
        if result['checkpoint']!=receipt['sha256']:
            raise ValueError('Checkpoint changed during transfer')
        if target.exists() or target.is_symlink():
            raise FileExistsError(target)
        folder.rename(target)
    return dict(restored=str(target),revision=result['revision'],checkpoint=result['checkpoint'],
                views=list(result['views']))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--save',type=Path,required=True)
    p.add_argument('command',choices=['resume','export'])
    p.add_argument('--output',type=Path)
    a=p.parse_args()
    if a.command=='export' and not a.output:p.error('Specify --output outside the campaign')
    if a.command=='resume':
        result=resume(a.save)
    else:
        from portable import package
        result=package(a.save,a.output)
    print(encode(result).decode())


def stage_device(root, target):
    """Publish a data-only checkpoint after verifying it in a temporary folder."""
    root = root.resolve()
    target = target.absolute()
    require(not target.is_symlink() and not target.exists() and target.parent.is_dir()
            and not target.parent.is_symlink() and root not in target.resolve().parents,
            'Use a new device folder outside the save under an existing local directory')
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / 'device.zip'
        export(root, archive)
        return restore(archive, target)
