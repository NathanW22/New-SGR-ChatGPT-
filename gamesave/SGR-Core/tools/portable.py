"""Build one complete, reopenable game. Engine files and live campaign records stay separate."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile
import zipfile
from campaign_handoff import export as snapshot_export, resume
from campaign_save import load, read, require, encode
from update_game import MANIFEST, VERSION, release, rebuild_folder, digest
from ui_edit import load as ui_state
from seamless_contacts import export as contacts
from loadout import export as loadout


def package(save, target, *, expected_checkpoint=None, installation=None):
    save, target = Path(save).resolve(),Path(target).resolve()
    installed = Path(installation).resolve() if installation is not None else save
    core = installed/'SGR-Core'
    require(target.suffix=='.zip' and not target.exists() and save not in target.parents,
            'Choose a new ZIP outside the campaign')
    meta=read(core/MANIFEST)
    require(meta['version']==VERSION and (core/'tools/portable.py').read_bytes()==Path(__file__).read_bytes(),
            'Use the matching installed exporter')
    before=load(save)
    if expected_checkpoint is not None and before['sha256']!=expected_checkpoint:
        raise ValueError('Campaign changed during diagnosis')
    card=resume(save)
    layout=ui_state(save/'ui')
    require(not layout.get('pending'),'Finish or cancel pending UI edits first')
    with tempfile.TemporaryDirectory(dir=target.parent) as work:
        work=Path(work)
        # The allowlisted snapshot includes verified private portrait and workshop files.
        snapshot_export(save,work/'snapshot.zip')
        with zipfile.ZipFile(work/'snapshot.zip') as z:
            z.extractall(work)
        isolated=work/'gamesave'
        require(load(isolated)==before and resume(isolated)==card,'Snapshot changed while packing')
        if expected_checkpoint is not None:
            from recovery import inspect
            if inspect(isolated)['status']!='healthy':
                raise ValueError('Recovered copy failed inspection')
        export_dir=work/'exports'
        export_dir.mkdir()
        contacts(isolated,export_dir/f'SGR-Contacts-{VERSION}.html')
        loadout(isolated,export_dir/f'SGR-Loadout-{VERSION}.html')
        from casebook import export as casebook
        casebook(isolated,export_dir/f'SGR-Casebook-{VERSION}.html')
        (work/'RESUME.json').write_bytes(encode(card))
        payload={p.relative_to(work).as_posix():p for p in work.rglob('*')
                 if p.is_file() and p.name!='snapshot.zip'}
        from workshop_archive import aliases
        links=aliases(meta)
        for name in [*meta['files'],MANIFEST]:
            if name in links:
                p=core/name
                require(not p.is_symlink() and digest(p.read_bytes())==meta['files'][name],
                        'Workshop copy differs from its manifest')
                continue
            payload['gamesave/SGR-Core/'+name]=core/name
        fixes=[]
        stamp=dict(owner='SGR',version=VERSION,format='folder',release=digest((core/MANIFEST).read_bytes()),
                   checkpoint=rebuild_folder(isolated,fixes))
        require(not fixes and stamp['checkpoint']['campaignDigest']==before['sha256'],'Update save before export')
        receipt=isolated/'SGR-RESUME.json'
        receipt.write_bytes(encode(stamp))
        payload['gamesave/SGR-RESUME.json']=receipt
        guide=(core/'docs/start-here.md').read_text(encoding='utf-8')
        guide=guide.replace('{SGR_VERSION}',VERSION)
        start=work/'START-HERE.md'
        start.write_text(guide,encoding='utf-8')
        payload['START-HERE.md']=start
        payload['ROADMAP.md']=core/'ROADMAP.md'
        payload['AGENTS.md']=start
        payload['SGR.py']=core/'tools/chat_entry.py'
        for name in ('Deepseek Version.md','SGR-1.5.3-DeepSeek-Audit.md'):
            source=installed.parent/'reference'/name
            if source.exists():
                payload['reference/'+name]=source
        archive=work/'full.zip'
        files={}
        with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as out:
            for name,path in sorted(payload.items()):
                require(not path.is_symlink() and path.is_file(),'Missing or linked game file')
                data=path.read_bytes()
                files[name]=hashlib.sha256(data).hexdigest()
                out.writestr(name,data)
            out.writestr('CONTENTS.json',encode(dict(version=VERSION,checkpoint=before['sha256'],files=files)))
        release(archive)
        with zipfile.ZipFile(archive) as check:
            require(check.testzip() is None and all(hashlib.sha256(check.read(n)).hexdigest()==h
                    for n,h in files.items()),'Package verification failed')
        require(load(save)==before and ui_state(save/'ui')==layout,'Campaign changed during export')
        from recovery import idle
        idle(save)
        os.link(archive,target)
    return dict(export=str(target),version=VERSION,revision=before['revision'],sha256=before['sha256'],
                files=len(files)+1)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--save',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(package(args.save,args.output)))
