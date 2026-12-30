"""Read-only resume cards and verified, portable campaign exports."""
import argparse
import os
import tempfile
import zipfile
from pathlib import Path
from campaign_save import load, locked, encode, read, require, RECORDS, SNAPSHOT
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
    suggestions,seen = [],set()
    for c in scene.get('choices') or []:
        if isinstance(c,str) and c.strip() and c.strip().lower() not in seen:
            seen.add(c.strip().lower())
            suggestions.append(c)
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
        'choices':suggestions[:6],'custom_input':ui.get('layout',{}).get('actions',{}).get('custom_input',True),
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
        for key in (*RECORDS,'appearance','world_sim','social','progression','factions','flight'):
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

