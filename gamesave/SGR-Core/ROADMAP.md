# SGR roadmap

**Baseline 1.24.0** · **Next milestone 1.25.0** · **Release goal 2.0.0** · [Merge procedure](docs/merge-policy.md) · [Generation catalog](docs/SKILLS.md) · [Open pull requests](https://github.com/NathanW22/New-SGR-ChatGPT-/pulls)

Read this file from the latest main branch before planning a change. A downloaded game includes the version of the plan that shipped with it. This plan describes game development. It never authorizes new campaign events.

Follow [engine review](docs/engine-review.md) for every milestone. Check the [scene and simulation design](docs/simulation.md) before adding character generation, time advancement or narrator inputs.

## Start here

[Parallel development guide](docs/parallel-development.md) · [PR summaries](https://github.com/NathanW22/New-SGR-ChatGPT-/actions) · [Live plan](https://github.com/NathanW22/New-SGR-ChatGPT-/blob/main/ROADMAP.md)

Run `python3 -B tools/roadmap.py --ready` to find planned work with shipped dependencies. Check the PR queue for an owner. Use `--task SGR-PARITY --json` to inspect shared code. Each PR gets an advisory impact summary in its Actions run. This also works locally with a PR snapshot. A downloaded ZIP stores the plan as of its release.

## The path to 2.0

| Release | Working foundation |
| --- | --- |
| 1.5.x | NPC and Gate compilers, persistent contacts, portraits and recorded asset recipes |
| 1.6.0 | Social memory, witness knowledge and outstanding promises |
| 1.7.0 | Advancement, loadouts and combat decisions |
| 1.8.0–1.8.1 | Faction standing, contracts, equipment registry and weighted Gate loot |
| 1.9.0 | Ship and crew, expanded roster, gear and story bank, complete cross-chat releases |
| 1.9.1 | Gate variety, location and faction guidance, automatic PR impact reports |
| **1.10.0** | **[Integrated scene context and campaign awareness](docs/scene-brief.md)** · one read-only brief for the current decision |
| **1.11.0** | **[Intelligent suggestions and action resolution](docs/action-director.md)** · equipment, time, risk and a seventh free action |
| **1.12.1** | **[Coronet and the Nine Pylons](docs/corellia.md)** · four canon decisions, linked jobs, shipyard Gate and local issue equipment |
| **1.12.0** | **[NPC autonomy, relationships and social networks](docs/actor-decisions.md)** · personal motives, schedules and witnessed consequences |
| **1.13.0** | **[Intelligence, investigations and mission generation](docs/investigations.md)** · evidence custody, reliability and competing leads |
| **1.14.0** | [Living factions](docs/regions.md), local supply, [NPC journeys and focused scenes](docs/simulation.md), and engine review |
| **1.15.0** | [NPC ambitions](docs/ambitions.md), contested jobs, personal advancement and career ties |
| **1.16.0** | [Living portraits](docs/portrait-continuity.md), observed equipment, recovery and [release verification](docs/merge-policy.md) |
| **1.16.1** | [Contributor assignments](docs/assignments.md), [1.17 pre-fill](docs/width-targets.md), expanded pools and private narrator flags |
| **1.17.0** | [Shared campaign views and verified transfers](docs/parity-matrix.md) · linked Play and portable folders |
| **1.18.0** | [Campaign diagnostics, recovery and long simulations](docs/recovery.md) |
| **1.19.0** | [Encounter history, elapsed time, local incident pilot and compact distribution](docs/encounters.md) |
| **1.20.1** | [Gear Browser and sourcing validation](docs/gear-import.md) |
| **1.20.0** | [Reputation, mistaken identities, delivered reports and corrections](docs/impressions.md) |
| **1.20.2** | [Trait framework, earned approaches and efficiency previews](docs/traits.md) |
| **1.20.3** | [Local leads, timed meetings and public response settlement](docs/pursuits.md) |
| **1.20.4** | [Public rotation, draw replay and 36 engine cases](skills/public-rotation.md) |
| **1.21.0** | [Independent journeys, route delays, earned travel efficiencies and public encounters](docs/transit.md) |
| **1.22.0** | [Reunions](docs/reunions.md), bounded private context, shared action checks and class generation |
| **1.22.1** | [Galaxy phone, tablet and Windows development plan](docs/native-clients.md), linked layout, offline review and session narrator tests |
| **1.23.0** | Versioned generators, verified gear and a native campaign selector |
| **1.24.0** | Device transfer, conflict handling and rollback rehearsal |
| **1.25.0** | Linked actions and replay across portable and native hosts |
| **2.0.0** | **The Living Galaxy** · release the integrated director after end-to-end compatibility checks |

The numbered plan is the current development sequence. Small fixes and data releases can land between milestones. Only shipped rows represent available features. Parallel contributors can prepare fixtures and independent content early. Confirm the owning interface before implementing a dependent feature.

**After 2.0.0** consider fleet warfare, settlements and planetary governance, generations and succession, procedural planetary exploration, multiplayer and historical eras. These are candidates without release commitments.

**Example of the intended experience.** A crew member recognizes a name in a port rumor. The director checks what the crew member actually heard, whether the contact can still be reached, and how much time remains on the contract. It can offer the player a chance to call, investigate, bargain or keep moving. Checking the rumor spends nothing. Choosing to travel uses the same flight quote and settlement as /ship. A missed deadline remains missed when the game moves to another chat.

[Returning NPC and pursuit design](https://github.com/NathanW22/New-SGR-ChatGPT-/issues/42) · [Public encounter design](https://github.com/NathanW22/New-SGR-ChatGPT-/issues/43). The archive work originally proposed as 1.18.1 shipped in 1.19.0.

## Work queue

The IDs below are stable across versions. This table drives the read-only planning command. Dependencies come first. The work leading to 2.0 follows the sequence above. Later items are ideas with no committed date. Existing files indicate where to start and where another branch could overlap.

| ID | Target | State | Depends on | Outcome | Existing files |
| --- | --- | --- | --- | --- | --- |
| SGR-SAVE | 1.9.0 | shipped | - | One independently loadable archive | tools/portable.py, tools/chat_entry.py, tools/campaign_save.py, tools/update_game.py, tools/backfill.py, tools/drift_check.py |
| SGR-FLIGHT | 1.9.0 | shipped | - | Crew, fuel, costs and interceptions | tools/flight.py, lib/core/flight.dart, tools/campaign_save.py, tools/flight_deck.py |
| SGR-BANK | 1.9.0 | shipped | - | Roster, all 24 faction kits and story references | lib/core/npc_compiler.dart, lib/core/npc_catalog.dart, lib/core/factions.dart, assets/seed.json, lib/core/story_bank.dart, lib/core/story_forge.dart, tools/cross_reference.py |
| SGR-WORLD | 1.9.1 | shipped | SGR-BANK | Site lore, narrator cards and Gate variety | lib/core/gate.dart, lib/core/inhabitants.dart, lib/core/narrative_context.dart, lib/core/generation.dart, assets/seed.json, tools/cross_reference.py |
| SGR-PLAN | 1.9.1 | shipped | - | Coordinate active and downstream work | ROADMAP.md, tools/roadmap.py, tools/test_roadmap.py, docs/parallel-development.md, .github/workflows/check.yml |
| SGR-CONTEXT | 1.10.0 | shipped | SGR-SAVE, SGR-BANK, SGR-WORLD | Assemble a read-only scene brief | lib/core/scene_brief.dart, lib/core/campaign_play.dart, tools/brief.dart, tools/chat_entry.py, tools/story_forge.dart, test/scene_brief_test.dart |
| SGR-PRESSURE | 1.11.0 | shipped | SGR-CONTEXT, SGR-FLIGHT | Rank current opportunities and deadlines | lib/core/scene_brief.dart, tools/factions.py, tools/world_sim.py, tools/social.py, tools/flight.py, lib/core/story_forge.dart, lib/core/action_director.dart, tools/decision.dart |
| SGR-CHOICES | 1.11.0 | shipped | SGR-PRESSURE | Offer six viable actions and a write-in | lib/core/story_forge.dart, lib/core/story_bank.dart, lib/core/campaign_play.dart, tools/campaign_handoff.py, lib/core/action_director.dart, tools/decision.py, test/action_director_test.dart, test/pressure_fixtures_test.dart, test/fixtures/pressure_cases.json |
| SGR-RESOLVE | 1.11.0 | shipped | SGR-CHOICES | Settle a confirmed outcome exactly once | tools/campaign_save.py, tools/progression.py, tools/flight.py, tools/factions.py, lib/core/campaign_folder.dart, tools/decision.py, tools/chat_entry.py, tools/test_decision.py, docs/action-director.md |
| SGR-SOCIAL | 1.12.0 | shipped | SGR-RESOLVE | Independent actors, relationships and witnessed memory | tools/social.py, tools/world_sim.py, lib/core/social.dart, lib/core/contact_web.dart, lib/core/relay.dart, lib/core/contact_book.dart, tools/social_life.py, tools/chat_entry.py, tools/seamless_contacts.py, tools/test_social_life.py, docs/actor-decisions.md |
| SGR-INTEL | 1.13.0 | shipped | SGR-SOCIAL | Investigations, evidence and missions | lib/core/story_forge.dart, tools/social.py, lib/core/contact_book.dart, tools/campaign_save.py, tools/intel.py, tools/decision.py, tools/chat_entry.py, tools/casebook.py, tools/preview/casebook.html, lib/core/action_director.dart, lib/core/campaign_play.dart, lib/core/scene_brief.dart, skills/investigation_bank.py, assets/intel_cases.json, tools/test_intel.py, test/intelligence_test.dart, docs/investigations.md |
| SGR-REGIONS | 1.14.0 | shipped | SGR-INTEL | Regional supply, faction operations and pricing | lib/core/faction_ledger.dart, tools/factions.py, tools/world_sim.py, tools/faction_gear.py, tools/regions.py, tools/test_regions.py, docs/regions.md, tools/capabilities.py, tools/test_capabilities.py, docs/engine/1.14.0.json, docs/engine-review.md, docs/simulation.md, tools/journeys.py, tools/test_journeys.py, tools/spotlight.py, lib/core/spotlight.dart, tools/population_trial.py |
| SGR-GENERATORS | 1.15.0 | shipped | SGR-REGIONS | NPC ambitions, career progress and hiring | tools/ambitions.py, tools/journeys.py, tools/world_sim.py, tools/spotlight.py, tools/test_ambitions.py, docs/ambitions.md, docs/engine/1.15.0.json,  lib/core/generation.dart, lib/core/npc_compiler.dart, lib/core/story_bank.dart, tools/asset_skills.py, tools/gear_import.py, tools/test_gear_import.py, test/fixtures/README.md |
| SGR-PORTRAITS | 1.16.0 | shipped | SGR-GENERATORS | Appearance, equipment and existing UI | docs/portrait-continuity.md, docs/engine/1.16.0.json, tools/release_check.py, tools/check_integration.py, tools/test_release_check.py, tools/test_portrait_view.py, tools/portrait_view.py, tools/portrait_brief.py, tools/asset_bridge.py, lib/core/contact_book.dart,  tools/appearance.py, lib/core/portrait.dart, tools/seamless_contacts.py, tools/ui_edit.py, tools/loadout.py |
| SGR-PARITY | 1.17.0 | shipped | SGR-RESOLVE, SGR-PORTRAITS | Native gameplay and cross-host transfer | docs/consequences.md, tools/consequences.py, tools/test_consequences.py, docs/story-direction.md, lib/core/story_focus.dart, test/story_focus_test.dart,docs/context-diet.md, test/fixtures/context_diet.json, docs/polish-pack.md, test/fixtures/polish_pack.json, docs/state-engine.md, tools/prose_lint.py, test/fixtures/state_engine.json, docs/engine-inputs.md, test/fixtures/engine_inputs.json, docs/narrator-flags.md, tools/narrator_flags.py, tools/test_narrator_flags.py, test/fixtures/narrator_flags.json, lib/core/sandbox_context.dart, test/sandbox_context_test.dart, lib/play.dart, lib/core/campaign_play.dart, tools/portable.py, tools/chat_entry.py, tools/backfill.py, tools/test_handoff.py, test/campaign_folder_test.dart, tools/campaign_handoff.py, tools/test_parity.py, test/fixtures/linked_turn.dart, test/fixtures/transfer_parity.json, docs/parity-matrix.md |
| SGR-REBUILD | 1.18.0 | shipped | SGR-PARITY | Simulation, migration and compatibility trials | tools/soak.dart, tools/recovery.py, tools/continuity_trial.py, tools/test_recovery.py, test/rebuild_test.dart, docs/recovery.md, tools/update_game.py, tools/backfill.py, tools/test_update.py, tools/check_integration.py |
| SGR-ENCOUNTERS | 1.19.0 | shipped | SGR-REBUILD | Record confirmed encounters and local incidents | tools/encounters.py, tools/public_events.py, tools/world_sim.py, tools/campaign_save.py, tools/workshop_archive.py, assets/public_events.json, tools/update_game.py |
| SGR-IMPRESSIONS | 1.20.0 | shipped | SGR-ENCOUNTERS | Track how each person learned a claim | tools/impressions.py, docs/impressions.md, tools/test_impressions.py, tools/social.py, tools/intel.py, tools/consequences.py, tools/encounters.py |
| SGR-GEAR-PREVIEW | 1.20.1 | shipped | SGR-IMPRESSIONS | Reproduce gear previews without issuing loot | tools/gear_browser_export.py, tools/test_gear_browser_export.py, tools/cross_reference.py, docs/gear-import.md |
| SGR-TRAITS | 1.20.2 | shipped | SGR-GEAR-PREVIEW | Earned play styles and bounded efficiency previews | tools/trait_lab.py, tools/test_trait_lab.py, skills/trait_bank_121.py, skills/trait_cards_121.json, test/fixtures/trait_bank.v1.json, skills/traits-121.md, docs/traits.md |
| SGR-LEADS | 1.20.3 | shipped | SGR-IMPRESSIONS, SGR-TRAITS | Local searches and timed public responses | tools/pursuits.py, tools/test_pursuits.py, tools/spotlight.py, tools/campaign_save.py, tools/public_events.py, docs/pursuits.md |
| SGR-TRIGGERS | 1.20.4 | shipped | SGR-LEADS | Rotate public incidents using saved history | tools/trigger_automation.py, tools/public_events.py, skills/public_events_121.py, tools/test_rotation.py, docs/trigger-automation.md |
| SGR-PURSUITS | 1.21.0 | shipped | SGR-TRIGGERS | Independent journeys and public encounters | tools/transit.py, tools/transit_demo.py, tools/test_transit.py, tools/pursuits.py, docs/transit.md, tools/flight.py, tools/world_sim.py, tools/ambitions.py, tools/public_events.py, tools/journeys.py, tools/regions.py |
| SGR-REUNIONS | 1.22.0 | shipped | SGR-PURSUITS | Reunions and shared resolution | tools/pursuits.py, tools/test_reunions.py, docs/reunions.md, tools/spotlight.py, lib/core/spotlight.dart, lib/core/action_director.dart, lib/core/campaign_play.dart, tools/decision.py |
| SGR-NATIVE | 1.22.1 | shipped | SGR-PARITY | Scaled linked campaign and provider setup in Flutter source | docs/native-clients.md, skills/native-campaign.md, lib/main.dart, lib/ai_center.dart, lib/campaign_deck.dart, lib/play.dart, lib/narrator.dart, lib/contacts.dart, lib/core/contact_book.dart, test/native_deck_test.dart, test/narrator_transport_test.dart, tools/native_preview_test.dart |
| SGR-GEN-COMPAT | 1.23.0 | shipped | SGR-REUNIONS | Versioned generation and compatibility | tools/generate.dart, lib/core/npc_compiler.dart, lib/core/gear_tables.dart, lib/core/gate.dart, skills/class_options_122.py, tools/test_class_menu.py, lib/core/generator_contract.dart, skills/generator-compat.md, test/generator_compat_test.dart |
| SGR-SHELF | 1.23.0 | shipped | SGR-NATIVE, SGR-GEN-COMPAT | Stage verified data and choose a checkpoint | lib/core/campaign_shelf.dart, lib/campaign_shelf.dart, tools/campaign_handoff.py, test/campaign_shelf_test.dart |
| SGR-DEVICE-TRANSFER | 1.24.0 | shipped | SGR-SHELF | Private file exchange, rollback by retention and comparison in source | docs/native-clients.md, docs/device-exchange.md, tools/campaign_handoff.py, tools/device_exchange.py, lib/core/campaign_folder.dart, lib/core/device_exchange.dart, lib/campaign_shelf.dart, tools/portable.py |
| SGR-QUALIFY | later | proposed | SGR-DEVICE-TRANSFER | Qualify signed clients and optional private backup on hardware | docs/native-clients.md, android/app/src/main/kotlin/com/sgrgame/star_gate_runner/MainActivity.kt, windows/runner/flutter_window.cpp |
| SGR-LINKED-ACTIONS | 1.25.0 | planned | SGR-DEVICE-TRANSFER | Shared action receipts for the native and portable campaign hosts | lib/core/campaign_play.dart, lib/core/campaign_folder.dart, tools/campaign_save.py, tools/decision.py |
| SGR-GALAXY | 2.0.0 | planned | SGR-LINKED-ACTIONS | The Living Galaxy release | lib/core/campaign_play.dart, tools/campaign_save.py, tools/portable.py, tools/check_integration.py |
| SGR-ATLAS | 1.12.1 | shipped | SGR-BANK | Validate species and distinguish regions from named locations | assets/seed.json, tools/cross_reference.py, lib/core/sites.dart, tools/test_cross_reference.py, docs/data-authoring.md, skills/corellia.py, tools/corellia.py, lib/core/corellia.dart, lib/core/civic.dart, lib/core/network.dart, lib/core/front.dart, lib/core/narrative_context.dart, test/corellia_test.dart, tools/test_corellia.py, docs/corellia.md, skills/accord_roster.json, docs/aegis-accord.md, test/fixtures/aegis_accord.json |

## What counts as done

- **SGR-SAVE** — Verify a clean extraction, replay a fixed seed and transfer another turn without a prior chat or an earlier ZIP. Always package the full game.
- **SGR-FLIGHT** — Quote, preview, intercept and settle on an isolated campaign. Confirm no duplicate wages on retry. Preserve unknown berths and empty crew.
- **SGR-BANK** — Keep named actors on stable IDs. Validate case references and equipment alongside the original class generator. Record waivers explicitly.
- **SGR-WORLD** — Check card coverage, isolate narrator knowledge, preserve existing Gate records and replay new draws at a fixed seed.
- **SGR-PLAN** — Resolve a source or installed path, show direct and downstream effects, distinguish missing PR data from an empty queue, and skip the current PR.
- **SGR-CONTEXT** — From one checkpoint produce separate host and player views. Use observed identities, not private names. Reading the same snapshot twice leaves every record unchanged. Prove it with a masked contact and a pending interception.
- **SGR-PRESSURE** — Rank unresolved decisions before deadlines, then relevant promises, faction consequences and local opportunities. Record the supporting event IDs privately. Test ties, expired offers, unavailable actors and a ship without a verified berth.
- **SGR-CHOICES** — Build six distinct legal actions and one free action. Verify costs and locations before offering them. Keep the approved layout and saved choices on reload. Test a blocked route and a free action outside the list.
- **SGR-RESOLVE** — Delegate to the existing responsible system. Use the same proposal for preview and commit. Reject stale revisions and confirm replay never repeats money, XP, travel or knowledge. Finish a pending resolution before selecting a new scene.
- **SGR-SOCIAL** — Run two actors with independent schedules and limited knowledge. Show trust, loyalty, rivalry, attraction and personal boundaries changing only through recorded interactions. Keep a failed relay from spreading a rumor.
- **SGR-INTEL** — Generate a mission with two ways to investigate it. Preserve the source, reliability, custody and contradictions of every clue. Verify that possession of a recording does not imply possession of the original evidence. The first sandbox context changes from [Batch A](docs/context-diet.md) landed here. Finish folder limits, policy and parser work in SGR-PARITY. Batch B anchoring, the state and polish proposals, prose checks and local narrator review tools are staged for that work. Calibrate proposed numbers and version seeded pool changes before activating them. Keep flag content out of player files and live narration. Keep signed referrals, dismissed claims, handoffs, replay and a single mission award intact. The first PC betrayal rule now runs through linked witnesses and timed, private delivery. Extend this pattern to other events and faction standing with explicit visibility and replay tests. SGR-REGIONS can build on resolved public findings without disclosing sealed files.
- **SGR-REGIONS** — Demonstrate one supply interruption changing local prices and a faction offer, with an observed warning and a way to intervene. Replaying a receipt must never pay twice.
- **SGR-GENERATORS** — First generate bounded personal goals with real prerequisites, interruption rules and evidence of completion. Test competing workers, earned point allocation, repeated short turns and a two-person scene in a large save. Verify locked ambition inputs, overlapping work, coverage of all compiler motives, reversible pauses, bounded AP spending and private career ties.
- **SGR-REBUILD** — Extend cross-generator tests to locations, missions, intelligence, organizations, merchants, relationships, events, companions, ships, investigations, dialogue and consequences. Test formal promotion decisions separately from eligibility. Preserve seed replay, context locks and archived provenance. Run long, seeded campaigns across host changes and interruptions. Test restoration, repeated updates and rollback. Report any drift in relationships, equipment, appearance, decisions or time.
- **SGR-ENCOUNTERS** — Compare Day 9 arrivals, elapsed meetings, early intervention and walk-away outcomes. Verify all archive paths after extraction.
- **SGR-IMPRESSIONS** — Distinguish witnessed, alleged, failed, repeated and corrected accounts. Exercise mistaken identity and conflicting reports.
- **SGR-GEAR-PREVIEW** — Regeneration matches the pinned sheets. Repeated draws replay exactly and no preview edits a save. All ten sourcing fixtures pass reference checks.
- **SGR-TRAITS** — Check player receipts, autonomous projects, safe scene cues, earned tier replacement, discounts and untouched saves.
- **SGR-LEADS** — Require local proof, duty, correction and expiry tests. Replay the late intervention and verify the clock and receipt.
- **SGR-TRIGGERS** — Verify 32 cause and trait pairs, 22 automation examples, all 36 D-015 cases and unchanged saved incidents.
- **SGR-PURSUITS** — Require evidence, motive and route independently of traits. Test stale efficiency quotes, replay, cost floors and linked parity. Find, miss or abandon a lead without privileged knowledge. Test routes, surprise, public responses, participant availability and a quiet day.
- **SGR-REUNIONS** — Revisit an old contact without repeating a disclosure. Compare authorized actions, outcomes and privacy across hosts.
- **SGR-NATIVE** — Review all eight panels from compact and expanded windows, preserve draft text and the ledger, verify both narrator formats on loopback and render three development previews. Device packages remain separate.
- **SGR-SHELF** — Check a fresh data-only copy, reject stale or inconsistent folders and compare the untouched source.
- **SGR-DEVICE-TRANSFER** — Verify both transfer directions, held conflicts, refusals, interrupted copies, local comparison and recovery from the retained checkpoint with real state and simulated clients. Source scope only.
- **SGR-LINKED-ACTIONS** — Replay one equipment change, contact, Gate, public event and reunion across hosts. Compare receipts, reject stale or duplicate writes and keep unsupported actions paused.
- **SGR-QUALIFY** — Round-trip a verified campaign through Android and Windows. Test simultaneous edits, offline play, interrupted upload, revoked access, rollback and signed distribution using [the device gates](docs/native-clients.md).
- **SGR-GEN-COMPAT** — Verify equivalent legacy draws, reject ambiguous aliases, validate every gear reference, test legal faction locks and keep private fields out of previews. Re-pin only after comparing the complete source export.
- **SGR-GALAXY** — Follow one investigation across a journey, a faction deadline and a later reunion. Verify independent world changes, witnesses, costs and six contextual choices plus a write-in. Repeat in a fresh chat and the native client from the same complete game archive.
- **SGR-PARITY** — Extend the approved Intel, Galaxy, Missions, Ship and History views with the same observation limits. Run a fixed campaign through a decision, interruption, export and fresh import. Compare clock, resources, actors, known facts, pending choices and UI. Exercise both hosts and report unsupported differences. Require two consecutive migration passes without drift.
- **SGR-ATLAS** — Close a specific validator waiver with reviewed records and a regression test. Keep deliberately ambiguous identities distinct. Three generic place labels now have reviewed records. Corellia is LOC034. All three ARC species are resolved. Keep the six witnessed jobs replayable, the local stock restricted and the four former waivers closed. SGR-INTEL uses the Coronet setting and the Aegis Accord warrant stages. Four Accord cases are playable in Story Forge. Autonomous enforcement is pending.
- **SGR-PORTRAITS** — Reuse the stored art when unchanged. A genuine appearance event must create a traceable revision without changing gameplay facts. Verify equipped items, injuries and recovery across character and contact views. Preserve the approved layout. Match dossier state across Python, Dart and the offline contacts view.

## Working alongside another contributor

1. Refresh main and inspect open PRs, including drafts. Search the work ID and the files you plan to touch. Offline, say which snapshot you used and recheck before merging.
2. Run `python3 -B tools/roadmap.py --files tools/flight.py tools/world_sim.py` from the source root. Use `--json` for structured results. A match signals shared code. A new file can still share a contract even if there is no match.
3. Put the work ID, base commit, intended files, interface changes and tests in the PR description. Use a draft PR to show active work when publication is authorized. Check for overlapping branches before editing the same interface. Split independent content, fixtures or adapters where practical. Do not treat a proposed feature as an existing API.
4. Reuse the campaign writer, generator IDs, asset records and original accounting rules. Never add a second truth for balances, deadlines, relationships or transit. Extend data in its owning table. Introduce a migration and fallback before retiring a field. Regenerate the installed core from source.
5. Keep the table and acceptance checks current in the same PR. Use proposed, planned, active, blocked or shipped. Describe a blocker and its PR below the table if work stalls. Keep completed IDs for downstream dependencies. Run the roadmap checker and [compatibility procedure](docs/merge-policy.md) before merging. Review the queue again after the push.

For example, a new pirate encounter belongs in the flight resolver and its tests. Return evidence and available responses to the director. A separate travel balance inside a story case would break wages and replay. A new story case can proceed in parallel by adding a roster-linked definition and a resolver fixture.
