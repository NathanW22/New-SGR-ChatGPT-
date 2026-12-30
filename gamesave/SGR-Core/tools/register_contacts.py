"""Freeze exact sources and outputs. Keep the private phone screen and campaigns external."""
from pathlib import Path
from asset_skills import pair, audit, record, sha, dump

root=Path(__file__).resolve().parents[1]
vault=root/'assets/workshop'
base=audit(vault)
tracked={r['output']['sha256'] for r in base.values()}
def add(name,kind,tool,method,roles,target,source,inputs=(),uses=(),**settings):
    spec=dict(name=name,kind=kind,tool=tool,method=method,roles=roles,uses=list(uses),
              provenance='source',settings=dict(settings,paths=list(inputs),release='1.5.2'))
    return record(vault,spec,pair(root/target),pair(root/source),[pair(root/f) for f in inputs])
def use(key,role,how):
    return dict(skill=key,role=role,how=how)
core=sorted(p.relative_to(root).as_posix() for p in (root/'lib/core').glob('*.dart'))
for name,page,files in [
    ('gate-dispatch','SGR-Gate-Dispatch.html',['tools/preview/web.dart','tools/preview/page.html']),
    ('portrait-studio','docs/SGR-Portrait-Studio.html',['tools/preview/studio.dart','tools/preview/studio.html','tools/preview/original-triptych.js','assets/concept/style.json']),
    ('story-forge','docs/SGR-Story-Forge.html',['tools/preview/story.dart','tools/preview/story.html','tools/story_forge.dart'])]:
    if sha((root/page).read_bytes()) in tracked:
        continue
    parent=next(pin for pin in base if pin.startswith(name+'@'))
    uses=[use(parent,'workflow','Keep the original offline compiler and template workflow. Rebuild against the updated source.')]
    if name!='gate-dispatch':
        uses+=base[parent]['spec']['uses']
    add(name,'interface','Dart JS and Python','Run python3 tools/preview/build.py. Source art comes from the pinned recipe.',{'workflow':'Rebuild the offline interface from Dart and HTML.'},page,'tools/preview/build.py',files+core,uses)
master=add('contact-network','painting','image_gen__imagegen','Paint twenty newly generated characters as four columns and five rows, in network order.',
           {'identity':'Twenty original spaceport, workshop, Temple and intelligence contacts. Preserve the subject order.',
            'style':'Warm portrait illumination, realistic age, fine brush textures and cool edge light.'},
           'assets/concept/contact-network.png','tools/preview/network-art.js',['tools/contact_network.dart'],
           prompt=(root/'tools/preview/network-art.js').read_text().split(chr(96))[1],transparent_background=False)
tiles=[]
for i in range(24):
    original=i<4
    pin=add('contact-thumbnail','portrait','Playwright Chromium',
        'Render the exact supplied thumbnail window from IMG_1449.webp. The private screen is referenced by digest.' if original else 'Display the assigned panel of the original twenty-person study in a separate image window.',
        {'identity':'Last observed presentation for profile tile '+str(i)},
        'assets/contacts/'+str(i)+'.png','tools/preview/'+('contacts-art.cjs' if original else 'network-tiles.cjs'),
        uses=[] if original else [use(master,'identity','Use the face, light and wardrobe in panel '+str(i-4)+' counting from zero.')],
        tile=i,reference_sha256='a0647ef06337be58d0d8bc378fe24a0d1fd541fee145b76715638a1342ee5910' if original else sha((root/'assets/concept/contact-network.png').read_bytes()))
    tiles.append(pin)
web=add('npc-web','interface','Dart JS and Python','Run python3 tools/preview/build_contacts.py to insert one field and a private contact web into the original interface.',
        {'mechanics':'Age budget followed by backstory-driven linked sheets.'},'docs/SGR-NPC-Compiler.html','tools/preview/build_contacts.py',
        ['tools/preview/npc-original.html','tools/preview/web_contacts.dart','tools/preview/npc-web.js',*core])
screen=add('contact-screen','interface','Dart and HTML','Use the approved contacts projection. Supply a verified save to tools/contacts.dart. Only include the portrait revisions that match observed appearances.',
           {'layout':'Searchable mobile roster and layered dossier with explicit relay confirmation.'},
           'tools/preview/contacts.html','tools/contacts.dart',
           ['lib/core/contact_book.dart','lib/core/campaign_folder.dart','lib/core/relay.dart','lib/play.dart','lib/contacts.dart','tools/relay.dart','tools/network_branch.py','tools/contact_network.dart'],
           [use(master,'identity','Match the generated faces by observed fingerprint.'),use(web,'mechanics','Expose only discovered links, never private sheet data.')])
(root/'tools/preview/contacts-pins.json').write_bytes(dump({'layout':screen,'tiles':tiles}))
print('Verified',len(audit(vault)),'records')
