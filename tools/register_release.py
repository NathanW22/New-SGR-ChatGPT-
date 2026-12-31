"""Freeze the revised offline interfaces. Only public sources enter the game archive."""
import json
from pathlib import Path
from asset_skills import audit, dump, pair, record, read

root = Path(__file__).resolve().parents[1]
vault = root/'assets/workshop'
preview = root/'tools/preview'
base = audit(vault)
from corellia import source as board_source
if (root/"lib/core/corellia.dart").read_text() != board_source():
    raise ValueError("Regenerate the Corellia board")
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
    if 'tools/campaign_save.py' in files or 'tools/social.py' in files:
        files=list(dict.fromkeys([*files,'tools/social.py','tools/social_life.py','tools/consequences.py','tools/regions.py','tools/journeys.py','tools/spotlight.py','tools/world_sim.py','tools/corellia.py','tools/intel.py','assets/intel_cases.json']))
    if 'tools/campaign_save.py' in files:
        files=list(dict.fromkeys([*files,'tools/recovery.py','tools/campaign_handoff.py','tools/encounters.py','tools/public_events.py','assets/public_events.json','tools/workshop_archive.py']))
    if 'tools/journeys.py' in files or 'tools/ambitions.py' in files:
        files=list(dict.fromkeys([*files,'tools/ambitions.py','assets/career_exercises.json']))
    files=list(dict.fromkeys(f for f in files if f!=source))
    if 'tools/social.py' in files and 'tools/impressions.py' not in files:
        files = [*files, 'tools/impressions.py']
    if 'tools/campaign_save.py' in files or 'tools/spotlight.py' in files:
        files = list(dict.fromkeys([*files, 'tools/pursuits.py', 'tools/transit.py', 'tools/trait_lab.py', 'test/fixtures/trait_bank.v1.json']))
    if 'tools/public_events.py' in files and target!='assets/public_events.json':
        files=list(dict.fromkeys([*files,'tools/trigger_automation.py','assets/public_events.json']))
    spec = dict(name=name+'-1240', kind=kind, tool='Dart 3.14.4 and Python 3',
                method=method, roles=roles, uses=list(uses), provenance='source',
                settings=dict(paths=files, source=source, target=target, release='1.24.0'))
    return record(vault, spec, pair(root/target), pair(root/source), [pair(root/f) for f in files])


# Preserve the 1.8.1 imports. Record the compiler, input and six generated outputs separately.
for table in ('gear_registry','gate_loot_pools','consumables','crafting','materials_loc_join','relic_traits'):
    name=table.replace('_','-')
    live=table in ('gear_registry','gate_loot_pools')
    location='assets/' if live else 'test/fixtures/'
    ancestors=[parent(name+'-181@','data','Preserve the reviewed game entries and regenerate metadata.')] if live else []
    freeze(name,location+table+'.json','tools/gear_import.py',
           ['test/fixtures/sheet_export.json','test/fixtures/sheet_export.stamp.json','test/fixtures/polish_pack.json'],
           'Run python3 -B tools/gear_import.py with the pinned export, then repeat with --check. Keep conversion fixtures out of runtime equipment.',
           {'data':'Verified gear data.' if live else 'Provisional conversion fixture for review.'},ancestors,kind='data')

for name, pin, page, files in [
        ('gate-dispatch','c9b478','SGR-Gate-Dispatch.html',['web.dart','page.html']),
        ('portrait-studio','5283cc','docs/SGR-Portrait-Studio.html',['studio.dart','studio.html','original-triptych.js']),
        ('story-forge','ca9002','docs/SGR-Story-Forge.html',['story.dart','story.html'])]:
    inputs = ['tools/preview/'+f for f in files] + core
    if name == 'portrait-studio':
        inputs.extend(['assets/concept/style.json','assets/concept/portrait-direction.png'])
    if name == 'story-forge':
        inputs.extend(['tools/story_forge.dart','assets/concept/night-freight.png'])
    ancestor = parent(name+'-1201@'+pin,'workflow','Reuse the compiler workflow and its original art references.')
    freeze(name, page, 'tools/preview/build.py', inputs,
           'Run python3 tools/preview/build.py against the tracked source and referenced master art.',
           {'workflow':'Offline browser build.'},[ancestor])

freeze('dispatch-fingerprint','tools/dispatch_fingerprint.json','tools/refresh_dispatch.py',
       ['tools/drift_check.py','SGR-Gate-Dispatch.html','tools/preview/build.py','tools/preview/page.html','tools/preview/web.dart',*core],
       'Run python3 tools/refresh_dispatch.py immediately after the offline build. Verify with tools/drift_check.py.',
       {'data':'Dispatch output and transitive source fingerprints.'},kind='data')

web = freeze('npc-web','docs/SGR-NPC-Compiler.html','tools/preview/build_contacts.py',
             ['tools/preview/'+f for f in ['npc-original.html','web_contacts.dart','npc-web.js','factions.dart']]+core,
             'Run python3 tools/preview/build_contacts.py for the shared build selector, class and path locks, specialty choices and existing network generator.',
             {'mechanics':'Seed-compatible locked NPC generation.'},
             [parent('npc-web-1201@','mechanics','Preserve age-scaled networks and contextual inventories.')])
screen = freeze('contact-screen','tools/preview/contacts.html','tools/contacts.dart',
                ['lib/contacts.dart','tools/relay.dart',*core],
                'Export through dart tools/contacts.dart using a verified campaign.',
                {'layout':'Dossier and relay review.'},
                [parent('contact-screen-1201@','layout','Keep the layered dossier and player-visible network.'),
                 dict(skill=web,role='mechanics',how='Use only discovered contacts and visible links.')])
local = freeze('seamless-contacts','tools/preview/seamless_contacts.html','tools/seamless_contacts.py',
               ['tools/preview/contact-index.json','tools/portrait_view.py','tools/preview/contact_index.dart','lib/core/contact_book.dart',
                'tools/campaign_save.py','tools/progression.py','tools/social.py','tools/world_sim.py','tools/ui_edit.py','tools/portrait_brief.py','lib/core/relay.dart'],
               'Render public records with tools/seamless_contacts.py. Embed only last observed artwork and the local relay draft.',
               {'layout':'Inline mobile overview, four tabs and reversible navigation.'},
               [dict(skill=screen,role='layout',how='Use the same public fields and relay contract.')])
freeze('generator-compat','test/fixtures/generator_compat.v1.json','skills/generator_compat_123.dart',
       ['skills/generator-compat.md','test/generator_compat_test.dart','tools/generate.dart',*core],
       'Follow the generator compatibility guide. Replay 1.22.1 before accepting any change to draws.',
       {'data':'Preserve the reviewed seeded profiles and faction lock cases.'},kind='data')
freeze('gear-contract','lib/core/gear_contract.dart','skills/gear_contract_123.py',
       ['tools/gear_import.py','assets/gear_registry.json','assets/gate_loot_pools.json','test/fixtures/sheet_export.json','test/fixtures/sheet_export.stamp.json','test/fixtures/polish_pack.json'],
       'Verify the pinned inputs, then reproduce the paired asset digests and revision.',
       {'data':'Validate every gear reference before binding the two files.'},kind='data')
freeze('device-exchange','test/fixtures/device_exchange.v1.json','skills/exchange_cases_124.py',
       ['skills/device-exchange.md','docs/device-exchange.md','lib/core/device_exchange.dart','lib/core/campaign_folder.dart',
        'lib/core/campaign_shelf.dart','lib/campaign_shelf.dart','lib/core/contact_book.dart','tools/device_exchange.py',
        'tools/exchange.dart','tools/chat_entry.py','tools/host.dart','tools/local_host.py','tools/portable.py','tools/campaign_handoff.py',
        'android/app/src/main/kotlin/com/sgrgame/star_gate_runner/MainActivity.kt','windows/runner/flutter_window.cpp',
        'windows/runner/flutter_window.h','windows/runner/CMakeLists.txt','test/device_exchange_test.dart',
        'test/exchange_picker_test.dart','tools/test_device_exchange.py','tools/cross_reference.py'],
       'Follow skills/device-exchange.md. Regenerate the twelve synthetic cases and test both hosts before packaging.',
       {'data':'Lock the decision vocabulary and case counts.','workflow':'Compare and publish a new copy only.'},kind='data')
freeze('native-campaign','lib/campaign_deck.dart','tools/native_preview_test.dart',
       ['skills/native-campaign.md','docs/native-clients.md','lib/play.dart','lib/main.dart','lib/ai_center.dart',
        'lib/contacts.dart','lib/narrator.dart','lib/core/contact_book.dart','lib/core/campaign_play.dart','pubspec.yaml',
        'lib/campaign_shelf.dart','lib/core/campaign_shelf.dart','lib/core/campaign_folder.dart',
        'tools/chat_entry.py','tools/campaign_handoff.py','test/campaign_shelf_test.dart','test/fixtures/native_layout.v1.json',
        'test/native_deck_test.dart','test/campaign_folder_test.dart','test/narrator_transport_test.dart'],
       'Follow skills/native-campaign.md. Render the linked layout with local private inputs. Keep screenshots, endpoint secrets and saves outside the workshop.',
       {'layout':'Adaptive player card and campaign menus.','workflow':'Offline review and separate synthetic narrator check.'},
       [dict(skill=screen,role='layout',how='Use verified observed artwork and public local dossier navigation.')])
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
roster_source, = (vault/'roster-1160').glob('*/output/seed.json')
freeze('roster','assets/seed.json','skills/roster_1161.py',
       [roster_source.relative_to(root).as_posix(),'skills/roster_1161.json'],
       'Run python3 -B skills/roster_1161.py to reproduce voice revisions, location notes and additional residents from the archived roster. Compare with --verify.',
       {'data':'Reviewed species labels and stable NPC and location IDs.'},
       [parent('roster-1160@','data','Keep the prior roster and location lore.')],kind='data')
freeze('corellia-board','lib/core/corellia.dart','tools/corellia.py',[],
       'Run python3 -B tools/corellia.py to emit the Dispatch jobs. Use --verify to compare.',
       {'data':'Six linked Coronet leads and their competing outcomes.'},kind='data')
casebank=freeze('investigation-bank','assets/intel_cases.json','skills/investigation_bank_1200.py',
       ['test/fixtures/aegis_accord.json'],
       'Run python3 -B skills/investigation_bank_1200.py to rebuild the scenario bank and approved stage owners. Compare using --verify.',
       {'data':'Location locks, records, sources, reference clocks and Accord signatories.'},kind='data')
freeze('casebook','docs/SGR-Casebook.html','tools/casebook.py',
       ['tools/preview/casebook.html','tools/decision.py','tools/campaign_save.py'],
       'The standalone 1.20.0 exercise is unchanged. Run python3 -B tools/casebook.py to build the public exercise. For a private projection pass --save DIRECTORY --html FILE.',
       {'mechanics':'Replay original and recording routes on the same case.'},
       [dict(skill=casebank,role='data',how='Read the pinned evidence definitions and stage owners.')])
freeze('gear-browser','test/fixtures/gear_browser.v1.json','tools/gear_browser_export.py',
       ['test/fixtures/sheet_export.json','test/fixtures/sheet_export.stamp.json','examples/gear_browser.json','test/fixtures/canon_ownership.v1.json'],
       'Regenerate with python3 -B tools/gear_browser_export.py then use --check. Search and roll through SGR.py gear.',
       {'data':'Pin-verified browser dataset. Only eligible items enter seeded previews.'},kind='data')
freeze('public-rotation','assets/public_events.json','skills/public_events_121.py',
       ['test/fixtures/public_event.templates.v1.json','tools/public_events.py','tools/trigger_automation.py',
        'tools/test_rotation.py','skills/trait_cards_121.json','skills/public-rotation.md'],
       'Run python3 -B skills/public_events_121.py and repeat with --verify. Test every site and accepted response.',
       {'data':'Preserve original rows and append reviewed public incidents in ID order.'},kind='data')
freeze('trait-bank','test/fixtures/trait_bank.v1.json','skills/trait_bank_121.py',
       ['skills/trait_cards_121.json','tools/trait_lab.py','skills/traits-121.md','examples/trait_lab.json',
        'examples/trait_milestone.json','examples/trait_draft.json','examples/trait_quote.json'],
       'Run python3 -B skills/trait_bank_121.py then --verify. Run the trait lab tests and check every incident link.',
       {'data':'Validated background, milestone and efficiency cards with source, resolver and reproduction examples.'},kind='data')
freeze('class-options','lib/core/class_options.dart','skills/class_options_122.py',
       ['skills/class_roles_122.json']+['test/fixtures/'+n+'.v1.json' for n in ('creation_defaults','class_unique_tlc','classes_frontline','class_tlc_stealth_support')],
       'Run python3 skills/class_options_122.py and repeat with --verify. Validate the public menu and faction locks.',
       {'data':'Join the exact creation roster and publish only labels, identities and perk membership.'},kind='data')
freeze('portable-host','tools/sgr-host-linux-x64','tools/build_host.py',
       ['lib/creator.dart','test/class_build_test.dart','tools/test_class_menu.py','tools/test_reunions.py','test/reunions_test.dart','test/fixtures/reunion_evidence.v1.json','docs/reunions.md','docs/creation-defaults.md','tools/test_transit.py','tools/transit_demo.py','docs/transit.md','docs/start-here.md','tools/test_trigger_automation.py','tools/test_rotation.py','test/fixtures/trigger_automation.v1.json',
        'test/fixtures/local_leads.v1.json','test/fixtures/intervention_time.v1.json',
        'test/fixtures/table_manifest.v1.json','tools/host.dart','tools/exchange.dart','tools/device_exchange.py','tools/trait_lab.py','test/fixtures/trait_bank.v1.json','test/fixtures/canon_ownership.v1.json','tools/gear_browser_export.py','test/fixtures/sheet_export.json','test/fixtures/sheet_export.stamp.json','tools/impressions.py','tools/workshop_archive.py','tools/public_events.py','tools/encounters.py','assets/public_events.json','tools/package_release.py','tools/recovery.py','tools/update_game.py','tools/backfill.py','tools/continuity_trial.py','tools/narrator_flags.py','test/fixtures/narrator_flags.json','lib/narrator.dart','tools/appearance.py','tools/portrait_brief.py','tools/asset_bridge.py','tools/portrait_view.py','tools/release_check.py','tools/ambitions.py','tools/population_trial.py','tools/social_life.py','tools/world_sim.py','tools/journeys.py','tools/spotlight.py','tools/capabilities.py','docs/engine/1.24.0.json','lib/play.dart','tools/portable.py','tools/casebook.py','tools/preview/casebook.html','tools/decision.dart','tools/decision.py','tools/campaign_handoff.py','tools/campaign_save.py','tools/brief.dart','tools/local_host.py','tools/chat_entry.py','tools/story_forge.dart','tools/contacts.dart','tools/relay.dart','tools/contact_network.dart',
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
