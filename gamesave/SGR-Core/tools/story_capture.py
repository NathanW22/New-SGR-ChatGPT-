"""Store an approved Story Forge draft as a reusable asset, without making it canon."""
import argparse
import json
from pathlib import Path
import subprocess

from asset_bridge import BASE
from asset_skills import check, pair, preserve, record, verify
from campaign_save import read,load,locked

ROOT=Path(__file__).resolve().parents[1]


def capture(save,path):
    def work():
        snap=load(save)
        draft=read(path)
        expected=draft['basis'].get('checkpoint')
        check(expected is None or expected==snap['sha256'],'Draft belongs to a different checkpoint')
        inputs=draft['recipe']['request']
        from local_host import command
        args=command('story_forge')+['--host']
        if expected is not None:
            args+=['--save',str(save.resolve())]
        if 'actor' in draft['recipe']:
            args+=['--actor',draft['recipe']['actor']]
        replay=subprocess.check_output(args,input=json.dumps(inputs).encode(),cwd=ROOT)
        check(json.loads(replay)==draft,'The stored request does not reproduce the draft. Archive edited work separately.')
        revisions=list((BASE/'story-forge-1120').iterdir())
        check(len(revisions)==1,'Select the appropriate Story Forge revision')
        pin='story-forge-1120@'+revisions[0].name
        verify(BASE,pin)
        uses=[dict(skill=pin,role='workflow',how='Compile the linked scene from the recorded seed and locks.')]
        vault=save/'asset-skills'
        preserve(vault,[BASE],uses)
        spec=dict(name=draft['id'],kind='scene',tool='Dart Story Forge',method=draft['recipe']['method'],
                  settings={'request':inputs,'basis':draft['basis']},provenance='source',uses=uses,
                  roles={'setting':draft['preview']['location'],'story':draft['preview']['opening']})
        return record(vault,spec,('scene.json',path.read_bytes()),pair(ROOT/'tools/story_forge.dart'),
                      [pair(ROOT/k) for k in ['lib/core/story_forge.dart','lib/core/story_bank.dart',
                                               'lib/core/npc_compiler.dart','lib/core/campaign_folder.dart','lib/core/social.dart']])
    return locked(save,work)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--save',type=Path,required=True)
    parser.add_argument('draft',type=Path)
    a=parser.parse_args()
    print(capture(a.save,a.draft))
