"""Freeze the revised offline interfaces. Only public sources enter the game archive."""
import json
from pathlib import Path
from asset_skills import audit, dump, pair, record, read

root = Path(__file__).resolve().parents[1]
vault = root/'assets/workshop'
preview = root/'tools/preview'
base = audit(vault)
core = sorted(x.relative_to(root).as_posix() for x in (root/'lib/core').glob('*.dart'))


def parent(prefix, role, how):
    key, = [k for k in base if k.startswith(prefix)]
    return dict(skill=key, role=role, how=how)


def freeze(name, target, source, files, method, roles, uses=(), kind='interface'):
    spec = dict(name=name+'-160', kind=kind, tool='Dart 3.14.4 and Python 3',
                method=method, roles=roles, uses=list(uses), provenance='source',
                settings=dict(paths=files, release='1.6.0'))
    return record(vault, spec, pair(root/target), pair(root/source), [pair(root/f) for f in files])


for name, pin, page, files in [
        ('gate-dispatch','df23ce','SGR-Gate-Dispatch.html',['web.dart','page.html']),
        ('portrait-studio','577b89','docs/SGR-Portrait-Studio.html',['studio.dart','studio.html','original-triptych.js']),
        ('story-forge','e8f7ea','docs/SGR-Story-Forge.html',['story.dart','story.html'])]:
    inputs = ['tools/preview/'+f for f in files] + core
    if name == 'portrait-studio':
        inputs.append('assets/concept/style.json')
    if name == 'story-forge':
        inputs.append('tools/story_forge.dart')
    ancestor = parent(name+'-154@'+pin,'workflow','Reuse the compiler workflow and its original art references.')
    freeze(name, page, 'tools/preview/build.py', inputs,
           'Run python3 tools/preview/build.py against the tracked source and referenced master art.',
           {'workflow':'Offline browser build.'},[ancestor])

web = freeze('npc-web','docs/SGR-NPC-Compiler.html','tools/preview/build_contacts.py',
             ['tools/preview/'+f for f in ['npc-original.html','web_contacts.dart','npc-web.js','factions.dart']]+core,
             'Run python3 tools/preview/build_contacts.py to include additive faction choices and the existing network generator.',
             {'mechanics':'Seed-compatible locked NPC generation.'},
             [parent('npc-web-154@','mechanics','Preserve age-scaled networks and contextual inventories.')])
screen = freeze('contact-screen','tools/preview/contacts.html','tools/contacts.dart',
                ['lib/contacts.dart','tools/relay.dart',*core],
                'Export through dart tools/contacts.dart using a verified campaign.',
                {'layout':'Dossier and relay review.'},
                [parent('contact-screen-154@','layout','Keep the layered dossier and player-visible network.'),
                 dict(skill=web,role='mechanics',how='Use only discovered contacts and visible links.')])
local = freeze('seamless-contacts','tools/preview/seamless_contacts.html','tools/seamless_contacts.py',
               ['tools/preview/contact-index.json','tools/preview/contact_index.dart','lib/core/contact_book.dart',
                'tools/campaign_save.py','tools/social.py','tools/world_sim.py','tools/ui_edit.py','tools/portrait_brief.py','lib/core/relay.dart'],
               'Render public records with tools/seamless_contacts.py. Embed only last observed artwork and the local relay draft.',
               {'layout':'Inline mobile overview, four tabs and reversible navigation.'},
               [dict(skill=screen,role='layout',how='Use the same public fields and relay contract.')])
freeze('last-call','docs/SGR-Last-Call.html','tools/last_call.py',
       ['tools/preview/last-call.html','tools/social.py','tools/campaign_save.py','tools/world_sim.py'],
       'Run python3 tools/last_call.py. Resolve each path from an independent copy of the same opening. Keep custom actions pending for a narrator.',
       {'story':'A ferry, an obligation and a warning with uncertain delivery.',
        'layout':'Inline harbor illustration and a local two-perspective inspection panel.',
        'mechanics':'Six outcomes generated from the social resolver.'})
pins = json.loads(read(preview/'contacts-pins.json'))
(preview/'contacts-pins.json').write_bytes(dump(dict(layout=screen,seamless=local,tiles=pins['tiles'])))
print('Verified',len(audit(vault)),'records')
