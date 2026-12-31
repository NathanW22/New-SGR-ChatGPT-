"""SGR portable launcher. Run from an extracted trusted game ZIP. Python 3.11+."""
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent
SAVE=ROOT/'gamesave'
CORE=SAVE/'SGR-Core'
TOOLS=CORE/'tools'


def verify(files,base):
    for name,expected in files.items():
        path=base/name
        if not path.resolve().is_relative_to(base) or path.is_symlink() or not path.is_file():
            raise SystemExit('Missing or linked file: '+name)
        if hashlib.sha256(path.read_bytes()).hexdigest()!=expected:
            raise SystemExit('File differs from its recorded version: '+name)


def main():
    cmd,*args=sys.argv[1:] or ['resume']
    index=json.loads((ROOT/'CONTENTS.json').read_bytes())
    manifest='gamesave/SGR-Core/sgr-update.json'
    verify({manifest:index['files'][manifest]},ROOT)
    meta=json.loads((CORE/'sgr-update.json').read_bytes())
    sys.path.insert(0,str(TOOLS))
    verify({'tools/workshop_archive.py':meta['files']['tools/workshop_archive.py']},CORE)
    from workshop_archive import aliases, restore
    links=aliases(meta)
    verify({n:h for n,h in meta['files'].items() if n not in links},CORE)
    if any(not (CORE/n).exists() for n in links):
        restore(CORE,meta)
    verify({n:meta['files'][n] for n in links},CORE)
    from campaign_save import load, read, commit, require
    from campaign_handoff import resume
    from ui_edit import load as layout
    from flight import inspect
    from portable import package
    if cmd=='transit' and args==['demo']:
        from transit_demo import demo
        print(json.dumps(demo(),indent=2))
        return
    if cmd=='pursuits' and args==['demo']:
        from pursuits import demo
        print(json.dumps(demo(),indent=2))
        return
    if cmd=='traits' and args[:1] not in (['progress'],['efficiencies']):
        from trait_lab import main as trait_preview
        raise SystemExit(trait_preview(args))
    if cmd=='gear':
        from gear_browser_export import main as browse
        raise SystemExit(browse(['--preview', *args]))
    if cmd in ('doctor','recover'):
        from recovery import inspect as diagnose,recover
        if len(args)!=int(cmd=='recover'):
            raise SystemExit('Use doctor or recover NEW.zip')
        data=diagnose(SAVE) if cmd=='doctor' else recover(SAVE,Path(args[0]))
        print(json.dumps(data,indent=2))
        return
    snap=load(SAVE)
    require(read(SAVE/'pending_save_flush.json')==[], 'Pending save writes')
    if cmd=='pursuits':
        from pursuits import opportunities
        require(args==['--host'], 'Use pursuits demo or pursuits --host')
        data=dict(checkpoint=snap['sha256'],hostOnly=dict(openings=opportunities(snap['records'])))
    elif cmd=='traits':
        from trait_lab import read as bank
        if args==['efficiencies']:
            print(json.dumps(dict(checkpoint=snap['sha256'],previewOnly=True,
                                  offers=bank().incident_quotes(snap['records'])),indent=2))
            return
        require(args==['progress'] or (len(args)==3 and args[1]=='--host'), 'Use traits progress [--host NPC_ID]')
        private = len(args)==3
        view = bank().progress(snap['records'], args[2] if private else None)
        data = dict(checkpoint=snap['sha256'],previewOnly=True)
        data['hostOnly' if private else 'player']=view
    elif cmd=='verify':
        verify(index['files'],ROOT)
        require(index['checkpoint']==snap['sha256'] and read(ROOT/'RESUME.json')==resume(SAVE),
                'The original package and this checkpoint differ')
        data={'verified':len(index['files']),'checkpoint':snap['sha256'],'version':index['version']}
    elif cmd in ('resume','brief'):
        require(not args or cmd=='brief' and args in (['--host'],['--text']), 'Use brief [--host or --text]')
        from local_host import command
        invocation=command('brief')+[str(SAVE)]
        result=json.loads(subprocess.check_output(invocation+(['--host'] if '--host' in args else [])))
        require(result['checkpoint']==snap['sha256'],'Checkpoint changed during inspection')
        if cmd=='brief':
            if '--text' in args:
                print(result['text'])
            else:
                print(json.dumps(result,indent=2,ensure_ascii=False))
            return
        data=resume(SAVE)
        require(data['checkpoint']==result['checkpoint'],'Campaign changed during resume')
        data['brief']=result['player']
        data['layout']=layout(SAVE/'ui')['layout']
    elif cmd=='portrait':
        from portrait_view import inspect as portraits
        data=portraits(SAVE,snap,args)
    elif cmd=='events' and args[:1]==['demo'] and len(args)<=2:
        from public_events import demo
        data=demo(*args[1:])
    elif cmd=='events':
        from public_events import view, draft
        require(len(args)<=1, 'Use events or events HANDLE')
        data=draft(snap,args[0]) if args else {'nearby':view(snap['records'])}
    elif cmd=='region':
        from regions import view, draft, demo
        if not args:
            data=dict(checkpoint=snap['sha256'],**view(snap['records']))
        elif args==['demo']:
            data=demo()
        else:
            require(len(args) in (2,3),'Use region [demo | post LANE DESK | crew/express/wait LANE]')
            data=draft(snap,*args)
    elif cmd=='ambitions':
        from ambitions import inspect as career, demo, offer
        if args==['demo']:
            data=demo()
        elif args==['--offer']:
            data=dict(checkpoint=snap['sha256'],hostOnly=offer(snap['records'],json.load(sys.stdin)))
        else:
            require(len(args)==2 and args[0]=='--host','Use ambitions demo, --offer or --host ID')
            data=dict(checkpoint=snap['sha256'],hostOnly=career(snap['records'],args[1]))
    elif cmd=='capabilities':
        from capabilities import describe
        require(len(args)<=1,'Use capabilities [system]')
        data=describe(*args)
    elif cmd=='impressions':
        from impressions import demo, view
        if args==['demo']:
            data=demo()
        else:
            require(len(args)==2 and args[0]=='--host','Use impressions demo or impressions --host ID')
            data=dict(checkpoint=snap['sha256'],hostOnly=view(snap['records']['social'],args[1]))
    elif cmd=='betrayal':
        from consequences import draft
        require(len(args)>=3,'Use betrayal INTENT.json TARGET "established act" [ACTUAL_WITNESSES...]')
        data=draft(snap,read(Path(args[0])),args[1],args[2],args[3:])
    elif cmd=='effects':
        from consequences import project
        require(len(args) in (1,2),'Use effects INTENT.json [ACTOR]')
        data=project(SAVE,snap,read(Path(args[0])),args[1] if len(args)==2 else None)
    elif cmd=='spotlight':
        from spotlight import focus
        data=focus(SAVE,snap,args)
        from regions import bulletin
        local=bulletin(snap['records'])
        if local:
            data['localSupply']=local
    elif cmd=='story':
        from local_host import command
        require(len(args) in (1,2) and args[0].strip(), 'Use story "player action" [ACTOR]')
        data=json.loads(subprocess.check_output(command('brief')+[str(SAVE),'--story',*args]))
        require(data['checkpoint']==snap['sha256'],'Checkpoint changed during inspection')
        from regions import bulletin
        notes=bulletin(snap['records'])
        if notes:
            data['localSupply']=notes
        if len(args)==2:
            from consequences import cues
            data['actorPerspective']=cues(snap['records']['social'],args[1])
    elif cmd=='intel':
        from intel import view, themes, BANK
        require(args in ([],['--host']), 'Use intel [--host]')
        data=view(snap['records'])
        if args:
            data['host_only']={'available':{k:BANK['cases'][k]['title'] for k in themes(snap['records'])}}
    elif cmd=='investigate':
        from intel import draft
        require(len(args) in (1,2),'Use investigate SEED [THEME] or investigate CASE_ID')
        data=draft(snap,*args)
    elif cmd=='corellia':
        from corellia import guide
        require(args in ([],['--host']), 'Use corellia [--host]')
        data=guide(snap['records'],host=bool(args))
    elif cmd=='actors':
        from social_life import inspect as actors
        require(len(args) in (1,2) and args[0]=='--host','Private review only. Use actors --host [NPC_ID]')
        data=actors(snap,args[1] if len(args)==2 else None)
    elif cmd=='choices':
        from decision import plan
        require(args in ([],['--host']), 'Use choices [--host]')
        data=plan(snap,host=bool(args))
    elif cmd=='choose':
        from decision import choose
        require(len(args) in (1,2) and args[0].isdigit(), 'Use choose NUMBER or choose 7 "your action"')
        data=choose(snap,int(args[0]),args[1] if len(args)==2 else None)
    elif cmd=='ship':
        data=inspect(snap['records'])
    elif cmd=='views' and len(args)<=1:
        from campaign_handoff import views
        data=views(SAVE,*args)
    elif cmd in ('send','compare','receive') and len(args)==(2 if cmd=='receive' else 1):
        from device_exchange import exchange
        data=exchange(SAVE,cmd,*args)
    elif cmd=='device' and len(args)==1:
        from campaign_handoff import stage_device
        data=stage_device(SAVE,Path(args[0]))
    elif cmd=='transfer' and len(args) in (1,2):
        from campaign_handoff import export,views
        source=Path(args[1]).resolve() if len(args)==2 else SAVE
        if resume(source)['edit_pending']:
            raise ValueError('Finish the UI edit first')
        views(source)
        data=export(source,Path(args[0]))
    elif cmd=='restore' and len(args)==2:
        from campaign_handoff import restore
        destination=Path(args[1]).resolve()
        if SAVE.resolve() in destination.parents or Path(args[1]).is_symlink():
            raise ValueError('Choose a fresh directory outside the save')
        data=restore(Path(args[0]),destination)
    elif cmd=='pack':
        require(len(args)==1,'Use pack NEW_FILE.zip')
        data=package(SAVE,Path(args[0]))
    elif cmd in ('preview','commit'):
        from campaign_save import digest
        require(args,'Supply a proposal file')
        proposal=read(Path(args[0]))
        managed='decision' in proposal or 'intervene' in proposal
        if managed and cmd=='commit':
            require(len(args)==2 and args[1]==digest(proposal),'Preview this exact decision before commit')
        else:
            require(len(args)==1,'Supply one proposal file')
        result=commit(SAVE,proposal,preview=cmd=='preview')
        data={'revision':result['revision'],'checkpoint':result['sha256'],
              'clock':result['records']['clock_state'],'ship':inspect(result['records'])['ship'],
              'event':result['records']['history']['events'][-1]}
        if managed:
            data.update(preview_id=digest(proposal),credits=result['records']['character']['credits'])
    elif cmd in ('generate','story_forge','relay','contacts','campaign_check','contact_web','contact_network'):
        if cmd in ('contacts','relay','story_forge'):
            args=['--save',str(SAVE),*args]
        if cmd=='campaign_check':
            args=[str(SAVE)]
        if platform.system()=='Linux' and platform.machine()=='x86_64':
            binary=TOOLS/'sgr-host-linux-x64'
            if not os.access(binary,os.X_OK):
                binary.chmod(0o700)
            call=[str(binary),cmd]
        else:
            require(shutil.which('dart'),'Use a Linux x64 file host or install Dart with package dependencies')
            call=['dart',str(TOOLS/(cmd+'.dart'))]
        raise SystemExit(subprocess.run([*call,*args]).returncode)
    else:
        raise SystemExit('Use verify, doctor, recover NEW.zip, resume, capabilities, ambitions, portrait, events, region, brief, spotlight, story, impressions, betrayal, effects, intel, investigate, actors, choices, choose, ship, preview, commit, views [NAME], send NEW.sgrsave, compare INPUT.sgrsave, receive INPUT.sgrsave NEW_GAME.zip, device NEW_FOLDER, transfer NEW.zip [SOURCE_FOLDER], restore SNAPSHOT.zip NEW_FOLDER, pack, generate, gear, traits, pursuits, story_forge, contacts, contact_web, contact_network, relay or campaign_check')
    print(json.dumps(data,indent=2,ensure_ascii=False))


if __name__=='__main__':
    main()
