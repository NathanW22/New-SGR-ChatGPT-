"""Freeze release assets as reusable, versioned recipes. Run after the two web builds."""
from pathlib import Path
import json
import tempfile

from asset_skills import audit, pair, record, dump, sha, check
from demo_campaign import create
from campaign_handoff import resume

ROOT=Path(__file__).resolve().parents[1]
VAULT=ROOT/'assets/workshop'


def build():
    def add(name,kind,tool,method,roles,output,source,inputs=(),uses=(),settings=None):
        spec=dict(name=name,kind=kind,tool=tool,method=method,roles=roles,uses=list(uses),
                  settings=settings or {},provenance='source')
        return record(VAULT,spec,output,pair(ROOT/source),[pair(ROOT/k) for k in inputs])

    style=json.loads((ROOT/'assets/concept/style.json').read_text(encoding='utf-8'))
    original=style['original']
    art=pair(ROOT/original['image'])
    check(sha(art[1])==original['sha256'],'Study changed')
    master=add('portrait-study','painting',original['tool'],
        'Render three original character studies as one image. Preserve the study as the visual reference.',
        {'style':style['single']['finish'],'lighting':style['single']['light'],
         'layout':'Three equally wide portraits across a single 3:2 frame.'},
        art,original['script'],['assets/concept/style.json'],settings=original['args'])
    with tempfile.TemporaryDirectory() as temp:
        sample=Path(temp)/'gamesave'
        create(sample)
        card=resume(sample)
        public={k:card[k] for k in ('chapter','prose','objective','choices','location')}
    story=add('freight-opening','scene','Python 3.11+',
        'Create the independent Night Freight demo. Keep only the opening the player can see.',
        {'story':public['prose'],'setting':'A wire-mesh cargo lift below customs. The severed upper cable hangs in two pieces.',
         'prop':'A sealed freight crate. The source of the knocks stays out of sight.'},
        ('opening.json',dump(public)),'tools/demo_campaign.py',
        ['tools/builtin_skills.py','tools/campaign_handoff.py','tools/campaign_save.py','tools/world_sim.py',
         'tools/ui_edit.py','tools/appearance.py','tools/portrait_brief.py','tools/asset_skills.py','tools/asset_bridge.py'])
    shot=ROOT/'tools/preview/night-freight.js'
    prompt=shot.read_text(encoding='utf-8').split(chr(96))[1]
    painting=add('night-freight','painting','image_gen__imagegen',
        'Apply the painted style to a wide narrative scene. Use the supplied art for technique alone. The pilot design is a concept.',
        {'lighting':'One warm cage lamp against cold falling ribbons of light.',
         'palette':'Petroleum blue shadows, amber practical light and vermilion seal.',
         'layout':'A low diagonal view with a listening figure at left and an oversized crate at right.',
         'prop':'Riveted rectangular freight crate with scuffed dark seams and red seal.'},
        pair(ROOT/'assets/concept/night-freight.png'),'tools/preview/night-freight.js',
        [original['image']],[
          dict(skill=master,role='style',how='Transfer brushwork, edge light and textile detail without copying faces or a panel layout.'),
          dict(skill=story,role='setting',how='Keep the torn cable visible through mesh above the freight lift.'),
          dict(skill=story,role='story',how='Show the pilot listening at the sealed crate after three knocks. Preserve the mystery.')],
        dict(prompt=prompt,transparent_background=False,seed=None,model_version=None,
             replay='Replace the original local image path with inputs/000/portrait-direction.png.'))
    for label,html,stem,extra in (
        ('story-forge','docs/SGR-Story-Forge.html','story',['tools/preview/story.html','assets/concept/night-freight.png','tools/story_forge.dart']),
        ('gate-dispatch','SGR-Gate-Dispatch.html','web',['tools/preview/page.html']),
        ('portrait-studio','docs/SGR-Portrait-Studio.html','studio',
         ['tools/preview/studio.html',original['script'],'assets/concept/style.json',original['image']])):
        sources=sorted(p.relative_to(ROOT).as_posix() for p in (ROOT/'lib/core').glob('*.dart'))
        inputs=['tools/preview/'+stem+'.dart',*extra,*sources]
        add(label,'interface','Dart JS and Python',
            'Compile the Dart entry point and inline it into the HTML template. Rebuild with python3 tools/preview/build.py in the matching release.',
            {'workflow':'Compile a local, single-file HTML tool with the real SGR engine.',
             'layout':'Keep responsive controls usable on mobile and desktop.'},
            pair(ROOT/html),'tools/preview/build.py',inputs,
            [dict(skill=master,role='style',how='Embed the original image and style JSON as the fixed art study.')] if stem=='studio' else
            [dict(skill=painting,role='palette',how='Embed the Night Freight painting as the cover with its amber and teal palette.')] if stem=='story' else [],
            dict(release='1.5.1',input_paths=inputs))
    print('Verified',len(audit(VAULT)),'bundled asset skills')


if __name__=='__main__':
    build()
