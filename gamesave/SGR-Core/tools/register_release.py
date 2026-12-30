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
    if 'tools/progression.py' in files:
        files = [*files,'tools/flight.py','assets/gear_registry.json','tools/faction_gear.py','tools/factions.py','tools/faction_names.json']
    if 'tools/appearance.py' in files:
        files = list(dict.fromkeys([*files,'tools/portrait_brief.py','tools/asset_bridge.py',
                                   'tools/asset_skills.py','tools/world_sim.py','tools/social.py']))
    spec = dict(name=name+'-1110', kind=kind, tool='Dart 3.14.4 and Python 3',
                method=method, roles=roles, uses=list(uses), provenance='source',
                settings=dict(paths=files, source=source, target=target, release='1.11.0'))
    return record(vault, spec, pair(root/target), pair(root/source), [pair(root/f) for f in files])


# External tables arrived as generated data. Archive the actual imports and their
# attribution without presenting an unprovided spreadsheet generator as recovered.
for table in ('gear_registry', 'gate_loot_pools'):
    record(vault, dict(name=table.replace('_','-')+'-181', kind='data', tool='SGR sheets import',
           method='Preserve the published JSON from pull request 1. The sheet compiler was not supplied.',
           roles={'data':'Canonical equipment or weighted encounter data.'}, uses=[],
           provenance='imported', settings=dict(commit='e2658c77c1d99b3949d18d9d78795706e571c46b')),
           pair(root/'assets'/(table+'.json')),pair(root/'docs/gear-import.md'))

for name, pin, page, files in [
        ('gate-dispatch','e48d85','SGR-Gate-Dispatch.html',['web.dart','page.html']),
        ('portrait-studio','9d3e32','docs/SGR-Portrait-Studio.html',['studio.dart','studio.html','original-triptych.js']),
        ('story-forge','28da34','docs/SGR-Story-Forge.html',['story.dart','story.html'])]:
    inputs = ['tools/preview/'+f for f in files] + core
    if name == 'portrait-studio':
        inputs.extend(['assets/concept/style.json','assets/concept/portrait-direction.png'])
    if name == 'story-forge':
        inputs.extend(['tools/story_forge.dart','assets/concept/night-freight.png'])
    ancestor = parent(name+'-1100@'+pin,'workflow','Reuse the compiler workflow and its original art references.')
    freeze(name, page, 'tools/preview/build.py', inputs,
           'Run python3 tools/preview/build.py against the tracked source and referenced master art.',
           {'workflow':'Offline browser build.'},[ancestor])

freeze('dispatch-fingerprint','tools/dispatch_fingerprint.json','tools/refresh_dispatch.py',
       ['tools/drift_check.py','SGR-Gate-Dispatch.html','tools/preview/build.py','tools/preview/page.html','tools/preview/web.dart',*core],
       'Run python3 tools/refresh_dispatch.py immediately after the offline build. Verify with tools/drift_check.py.',
       {'data':'Dispatch output and transitive source fingerprints.'},kind='data')

web = freeze('npc-web','docs/SGR-NPC-Compiler.html','tools/preview/build_contacts.py',
             ['tools/preview/'+f for f in ['npc-original.html','web_contacts.dart','npc-web.js','factions.dart']]+core,
             'Run python3 tools/preview/build_contacts.py to include additive faction choices and the existing network generator.',
             {'mechanics':'Seed-compatible locked NPC generation.'},
             [parent('npc-web-1100@','mechanics','Preserve age-scaled networks and contextual inventories.')])
screen = freeze('contact-screen','tools/preview/contacts.html','tools/contacts.dart',
                ['lib/contacts.dart','tools/relay.dart',*core],
                'Export through dart tools/contacts.dart using a verified campaign.',
                {'layout':'Dossier and relay review.'},
                [parent('contact-screen-1100@','layout','Keep the layered dossier and player-visible network.'),
                 dict(skill=web,role='mechanics',how='Use only discovered contacts and visible links.')])
local = freeze('seamless-contacts','tools/preview/seamless_contacts.html','tools/seamless_contacts.py',
               ['tools/preview/contact-index.json','tools/preview/contact_index.dart','lib/core/contact_book.dart',
                'tools/campaign_save.py','tools/progression.py','tools/social.py','tools/world_sim.py','tools/ui_edit.py','tools/portrait_brief.py','lib/core/relay.dart'],
               'Render public records with tools/seamless_contacts.py. Embed only last observed artwork and the local relay draft.',
               {'layout':'Inline mobile overview, four tabs and reversible navigation.'},
               [dict(skill=screen,role='layout',how='Use the same public fields and relay contract.')])
trial=freeze('field-trial','docs/SGR-Field-Trial.html','tools/field_trial.py',
       ['tools/preview/field-trial.html','tools/progression.py','tools/campaign_save.py','tools/world_sim.py'],
       'Build both equipment branches with python3 tools/field_trial.py using the linked combat resolver.',
       {'story':'An isolated three-round deadline on a launch dock.','mechanics':'Resolve rounds, crates and AP with fixed inputs.','layout':'Offline decisions and custom action.'},
       [parent('last-call-160@','layout','Retain the local six choices, seventh narrator handoff and mobile presentation.')])
planner=freeze('loadout','tools/preview/loadout.html','tools/loadout.py',
       ['tools/progression.py','tools/campaign_save.py','tools/ui_edit.py','tools/appearance.py'],
       'Export with python3 tools/loadout.py using a verified save. Equipment changes are checkpoint-bound proposals.',
       {'layout':'Compact player loadout, milestone decisions and attribute planner.'},
       [dict(skill=trial,role='mechanics',how='Apply the same slots, earned equipment and point rules.')])
faction_list=freeze('faction-list','tools/faction_names.json','tools/preview/political_index.dart',core,
       'Run dart tools/preview/political_index.dart > tools/faction_names.json to extract named NPC factions.',
       {'data':'Stable compiler IDs and public names.'},kind='data')
ninth_pin=freeze('ninth-berth','docs/SGR-Ninth-Berth.html','tools/ninth_berth.py',
       ['tools/preview/ninth-berth.html','tools/progression.py','tools/campaign_save.py','tools/world_sim.py',
        'tools/demo_campaign.py','tools/appearance.py','tools/ui_edit.py','tools/social.py'],
       'Run python3 tools/ninth_berth.py. Each route signs a public contract, commits it and previews six follow-ups in isolation.',
       {'layout':'Compact offline decision deck.','story':'Six rival berth claims and their consequences.','mechanics':'Faction ledger settlement and desk transactions.'},
       [dict(skill=trial,role='layout',how='Reuse six choices and the custom narrator handoff.'),
        dict(skill=faction_list,role='data',how='Resolve both signatories by NPC compiler ID.')])
record(vault,dict(name='roster-191',kind='data',tool='Reviewed SGR location lore PR 7',
       method='Archive the supplied JSON from the reviewed roster revision.',
       roles={'data':'Expanded roster and stable character IDs.'},
       uses=[parent('roster-190@','data','Retain the earlier roster lineage.')],
       provenance='imported',settings=dict(commit='0e94d6bde91bd6ddbb0dfe1b5faa6b53b9bf90d9')),
       pair(root/'assets/seed.json'),pair(root/'docs/integration-191.md'))
freeze('portable-host','tools/sgr-host-linux-x64','tools/build_host.py',
       ['tools/host.dart','tools/decision.dart','tools/decision.py','tools/campaign_handoff.py','tools/campaign_save.py','tools/brief.dart','tools/local_host.py','tools/chat_entry.py','tools/story_forge.dart','tools/contacts.dart','tools/relay.dart','tools/contact_network.dart',
        'tools/contact_web.dart','tools/verify_update.dart','tools/generate.dart','tools/campaign_check.dart',
        'pubspec.yaml','pubspec.lock','tools/HOST-LICENSES.txt','lib/narrator.dart',*core],
       'On Linux x64 run flutter pub get with the locked packages and python3 tools/build_host.py using Dart 3.14.4. Retain original binary for byte identity.',
       {'workflow':'Dispatch native generators and replay checks without the SDK.'},kind='runtime')
freeze('flight-deck','docs/SGR-Flight-Deck.html','tools/flight_deck.py',
       ['tools/preview/flight-deck.html','tools/preview/ninth-berth.html','tools/progression.py','tools/campaign_save.py',
        'tools/world_sim.py','tools/demo_campaign.py','tools/appearance.py','tools/ui_edit.py','tools/social.py'],
       'Run python3 tools/flight_deck.py to assemble both crews, six routes and every interception branch from isolated previews.',
       {'story':'Last Light delivery exercise.','mechanics':'Verified voyage quotes, incidents and settlements.'},
       [dict(skill=ninth_pin,role='layout',how='Reuse the offline deck layout.'),
        dict(skill=trial,role='mechanics',how='Preview each decision on isolated state.')])
(preview/'loadout-pin.json').write_bytes(dump(dict(layout=planner)))
pins = json.loads(read(preview/'contacts-pins.json'))
(preview/'contacts-pins.json').write_bytes(dump(dict(layout=screen,seamless=local,tiles=pins['tiles'])))
print('Verified',len(audit(vault)),'records')
