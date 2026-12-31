# Star Gate Runner · 1.24.0

**[Development roadmap](ROADMAP.md)** · Check current work and dependencies before editing. Run `python3 -B tools/roadmap.py --files tools/flight.py` to see which milestones depend on that file.

**Update game** — When the player says “update game” and attaches the SGR release ZIP, pause gameplay. Follow [UPDATE-GAME.md](UPDATE-GAME.md) to validate, back up, install, rebuild and reconcile the current save. Never treat this command as a story action.

## 1.24.0 · Private device transfers

Use [device exchange](docs/device-exchange.md) for Galaxy and Windows clients. Run `python3 SGR.py send Departure.sgrsave` to prepare a private copy. Compare returns with `python3 SGR.py compare Return.sgrsave`. Only an explicit `python3 SGR.py receive Return.sgrsave Continued.zip` can write a new full game. Keep the original for rollback. Hold divergent histories, preserve both branches and never choose by timestamp. All three commands leave gameplay paused.

## 1.23.0 · Compatible generators and local campaigns

Use the [versioned generator contract](skills/generator-compat.md) for exact build names and safe restoration of missing IDs. Keep established builds and inventory intact. [Stage a verified copy](docs/native-clients.md) with `python3 SGR.py device NEW_FOLDER` and open Local campaigns in the Flutter client. Keep a single active writer. Opening a folder or browsing offline spends no turn.

## 1.22.1 · Galaxy and Windows development

[Native client plan](docs/native-clients.md) · [Render the approved layout](skills/native-campaign.md). The linked Flutter screen uses the current folder, existing menu projections and verified art. Review linked save offline spends no turn. AI Linking Center tests a selected endpoint with synthetic input only. The target devices are Samsung Galaxy phones, Galaxy tablets and Windows 11 Pro. This is Flutter source. Native installers, automatic sync and live model qualification remain open.

## 1.22.0 · Returning contacts

Read [the reunion contract](docs/reunions.md) before narrating a returning contact. Check private spotlight once per scene entry. The engine supplies a verified approach on the first shared turn. Keep the underlying journey private unless separately revealed. The [creation preview](docs/creation-defaults.md) offers compatible perks. Lock the class, either path or either specialty when generating an NPC. Sentient Gate occupants use the same rules.

## 1.21.0 · A way back

Use [independent journeys](docs/transit.md) to register established routes and personal commitments. NPCs with a motive and a lead can travel to the last place they met the player. Keep private travel and uncertainty intact. A possible meeting requires separate cast confirmation. Try `python3 -B SGR.py transit demo` in a portable game for four disposable histories.

## 1.20.4 · What happens on the street

[Public incidents](skills/public-rotation.md) rotate through 32 scenes across freight, market, transit and alley settings. On a committed turn at an established public site, use `world_updates.incidents` with one entry such as `{"site":"market","rotation":true}`. Reveal only the current local cue and let the player pass by. Use `python3 -B SGR.py events` to inspect available responses. Never schedule through a menu or infer a faction victory, pursuit, reward or attack from the template.

## New in 1.20.3 · Following a lead

Try `python3 -B SGR.py pursuits demo` for five disposable outcomes. [The local pursuit engine](docs/pursuits.md) checks motive, delivered information, prior contact, availability and a shared place. The new bank includes 72 cards, 12 backgrounds, 48 efficiency rules and 36 evidence scenarios. Earned efficiencies now settle time on eligible public interventions. `events` and `traits efficiencies` remain read-only. No maintenance turn is spent.

## New in 1.20.2 · Trait framework for 1.21

Run `python3 -B SGR.py traits progress` for earned milestones, `python3 -B SGR.py traits demo` for the same reunion under three backgrounds, or `python3 -B SGR.py traits efficiencies` to compare eligible public responses. The [trait engine](docs/traits.md) reads verified outcomes. Qualifying NPCs receive a private scene cue. Quotes do not spend resources. [Muse's content contract](skills/traits-121.md) includes the complete source and the next coverage targets.

## New in 1.20.1

The Gear Browser indexes 1,173 rows in nine sheets and hides locked future identities from search. Try `python3 -B SGR.py gear --search dagger --count 3` or `python3 -B SGR.py gear --roll cargo --pool weapons --tier C --count 3`. Run `python3 -B SGR.py gear` for filters. Each preview returns at most 50 rows and grants nothing. Only 537 items qualify. Named items stay hand-placed. Abilities, recipes and five historical artifact samples remain searchable for reference.

The approved revision retires RCP-0355 and RCP-0375 and promotes the Naboo Royal Gown to S. [Ownership](docs/canon-ownership.md) and [artifact effects](docs/artifact-corruption.md) are validated proposals. They do not change saved equipment, portraits or character state.

Additional proposals cover [unique Gate discoveries](docs/old-republic-gate-loot.md) and [Accord response](docs/accord-heat.md). These remain test data until a transaction can track custody and witnesses.

## New in 1.20.0

[Who believes what](docs/impressions.md) tracks how reports travel, how mistaken identities affect a reunion and when corrections arrive. Run `python3 -B SGR.py impressions demo` from the extracted game for a Day 4 to Day 190 return that leaves the campaign untouched.

The equipment registry now has 396 entries across 35 loot pools with 1,429 weighted entries. The 75 proposed artifacts remain outside inventory. The investigation bank includes 33 cases across 26 zones. The proposed Gate additions and expanded public-event catalog remain development fixtures.

## New in 1.19.0

[Coming back](docs/encounters.md) records confirmed NPC visits and direct exchanges. Practice earned before an arrival survives long time jumps. Public incidents can advance while you are away. Try `python3 -B SGR.py events demo freight` in a separate extraction for both outcomes without changing your campaign. The complete ZIP restores repeated workshop files locally on first launch.

## New in 1.18.0

Inspect saved progress with `python3 -B SGR.py doctor`. Use `python3 -B SGR.py recover ../SGR-recovered.zip` to rebuild damaged secondary records into a fresh complete game. Read [campaign recovery](docs/recovery.md) for interrupted updates, limits and the seeded year test. The original campaign and current decision stay in place.

## New in 1.17.0

Run `python3 -B SGR.py views intel` in the extracted game to review evidence without spending a turn. Galaxy, Missions, Ship and History share the same engine with linked Play. [Transfer instructions and host limits](docs/parity-matrix.md) explain how to copy a campaign into a fresh folder. Use `pack` for a complete game ZIP.

New NPC career tracks can draw from 72 practice steps across 12 objectives. Established tracks keep their sequence. Concealed equipment changes preserve the last observed portrait. Echani Duelist Silks can now drop from four Elite pools.

## New in 1.16.1

Read the [protocol](docs/length-width-protocol.md), [fit map](skills/README.md), [assignment board](docs/assignments.md) and [pre-fill contracts](docs/width-targets.md) before choosing work. The engine resolves outcomes. Narrators can record [private disagreements](docs/narrator-flags.md) after a successful scene.

The seed now has 211 distinct voices, 36 story cases, 21 investigation templates, six regional supply lanes and 58 scheduled residents. New draws can differ for the same seed because species, neutral names, paths, careers, contact occupations, cases and regional pools expanded. Preserve established sheets and receipts. Do not reroll a saved identity. Registry regeneration checks 30 reviewed amendments against the pinned source. The 24 possible incident-specific flight responses remain provisional until their risks have resolvers.

## New in 1.16.0

[Living portraits](docs/portrait-continuity.md) reuses verified contact artwork and tracks the appearance the player actually saw. In an extracted game use `python3 -B SGR.py portrait` to review the player. The [merge procedure](docs/merge-policy.md) checks the tested proposal, the resulting main branch and the remaining PR queue.

## New in 1.15.0

[Ambitions and hiring](docs/ambitions.md) adds personal practice goals, independent job selection, rivalries, working alliances and automatic NPC advancement. In a complete game try `python3 -B SGR.py ambitions demo` to see two hiring desks compete in an isolated save.

## New in 1.14.0

- [NPC journeys and scene entry](docs/simulation.md) covers off-screen work, earned progression, shared history and a reproducible 500-person test. Use `SGR.py spotlight` when someone enters.
- [Regional supply](docs/regions.md) connects local incidents, prices, relief and faction work. Try `python3 -B SGR.py region demo` in the full ZIP.
- [Engine review](docs/engine-review.md) records which decisions the game can resolve and what remains with the writer on every update.

## New in 1.13.0

[Social consequences](docs/consequences.md) now resolve a confirmed betrayal through firsthand witnesses and timed NPC reports. Preview an affected speaker's reaction before drafting their dialogue.

[Story direction](docs/story-direction.md) brings back up to two relevant moments from public history when writing a scene. Dialogue and pacing remain flexible. The same selector runs in native play and through `SGR.py story "player action"` in a portable chat.

[Investigation missions](docs/investigations.md) now follow evidence from its source to a public correction or sealed Accord referral. Nine scenario templates support two routes, contradictory testimony and a full live-custody warrant sequence. Try [The Hour Before Bidding](docs/SGR-Casebook.html) offline. Your separate casebook export contains only the saved public view. Mechanical case turns use the portable host.

[Sandbox context](docs/context-diet.md) now sends the local cast and public locations, with a smaller follow-up after generation. Hidden opening destinations and private routine goals stay out of that request.

## New in 1.12.1

[Corellia](docs/corellia.md) opens as the 27th Gate site. In Gate Dispatch, pick Corellia and open the Coronet shift board. Six jobs tie the port shutdown to racing, stolen designs, rival crews and a fuel lease hearing. Use `python3 -B SGR.py corellia` in a complete game export for the campaign guide. All four pending atlas decisions are closed.

The [Aegis Accord](docs/aegis-accord.md) adds 25 people and four Story Forge cases. Earlier vest and baton receipts, bonuses and ownership remain valid. Warrant scoring and prison gang dynamics are design fixtures for the intelligence milestone.

## New in 1.12.0

[Actor decisions](docs/actor-decisions.md) let contacts pursue plans on different shifts, respond to witnessed interactions and share reports through established links. Contacts show only known changes. A failed message teaches the recipient nothing.

The [data authoring guide](docs/data-authoring.md) accompanies eight pressure cases, expanded Story Forge locks, twelve flight incidents and progression beats for all twelve stats. This release also adds twelve items to the shared faction shops and four progression skills.

[Rebuild gear and loot tables](docs/gear-import.md) from the pinned export. The crafting, material, consumable and relic examples are test data for future systems.

## New in 1.11.0

[Choose a move](docs/action-director.md) from a checkpoint. Six suggestions and your own write-in share the same equipment, time and availability checks. The portable host previews a reviewed outcome before spending a turn. Open the [complete-game guide](docs/start-here.md) to resume play.

## New in 1.10.0

The [scene brief](docs/scene-brief.md) connects the saved decision to timed mission notes, inventory checks, outstanding promises and evidence. Open `/brief` in linked Play or run `python3 -B SGR.py brief --text` in the extracted game. The [approved release plan](ROADMAP.md) now runs through 1.22.0 and The Living Galaxy.

## New in 1.9.1

[Coordinate parallel work](docs/parallel-development.md) using the shared roadmap and automatic PR summaries. Run `python3 -B tools/roadmap.py --ready` for the next available milestones. [World content](docs/integration-191.md) expands the Gate pools and adds location and faction guidance.

## New in 1.9.0

[Start with the complete game](docs/start-here.md). Each player ZIP includes the updated game, current campaign, saved UI, offline tools, art, source, generation recipes and refreshed exports. From a project checkout run `python3 -B tools/portable.py --save gamesave --output SGR-1.16.1.zip` after updating the matching core.

[Ship and crew](docs/flight.md) adds paid crew, voyage planning, upgrades and mid-flight decisions to linked campaigns. Try [Last Light](docs/SGR-Flight-Deck.html) without changing your save. [Roster, faction equipment and Story Forge](docs/integration-190.md) expand together.

## New in 1.8.1

[Gear registry and Gate loot](docs/gear-import.md) adds 342 equipment records and 35 weighted encounter pools. Native Flutter and the file generator use the same tables for new sentient spawns. The existing offline Dispatch replay continues using its original equipment policy. The loadout planner and host enforce two-handed weapons and compatible off-hand gear. Existing faction rewards, unique items and saved gear stay intact.

## New in 1.8.0

Play [The Ninth Berth](docs/SGR-Ninth-Berth.html). Six captains hold valid claims on one surviving berth. Choose a contract, see who paid and who lost standing, then decide what to do at the faction desk. Open the HTML in a browser after downloading it. The exercise leaves the campaign alone.

[Faction contracts](docs/factions.md) bring 24 sponsor identities, influence, public rivalries, tier-based fees, introductions and signature equipment to linked campaigns. Use `/factions` for confirmed standings. The file-enabled host resolves offers and purchases through the existing campaign transaction.

The [generation catalog](docs/SKILLS.md) links every archived recipe to its exact source, inputs, output and contribution record. The two [project packages](.agents/skills) are bundled with releases. Run `python3 tools/skill_index.py` before publishing.

## New in 1.7.0

Play [Dock 12](docs/SGR-Field-Trial.html) to compare two loadouts, test six tactical moves, or send a seventh custom action to the narrator. The trial uses the campaign resolver and leaves the current checkpoint alone.

[Advancement and combat](docs/progression.md) adds persistent XP, AP banking and spending, milestone gear and skills, four-part combat decisions, retreat, defeat and one-time rewards. The linked Flutter menus read these records. Use the campaign host to resolve mechanics. Carrying a weapon does not equip it.

Prepare a loadout with `python3 tools/loadout.py --save gamesave --html loadout.html`. The exported plan can be previewed with the campaign tools. A confirmed loadout change updates the save revision without spending a gameplay turn.

## New in 1.6.0

Play [Last Call](docs/SGR-Last-Call.html) to try an isolated encounter with six paths and a seventh custom action for a narrator. Inspect both NPC perspectives after each decision. In one branch the dispatcher owes you a favor, but the guard never heard your warning.

[Social memory](docs/social.md) adds a 32-entry memory per character, one active goal, attributed reports, explicit receipt, deadlines, promises, directional reliability and recurring motifs. Story Forge can read the selected NPC's private perspective. Contacts shows only the player's side of shared evidence and obligations. Linked Play saves relay outcomes and expires turn-based commitments. The file-enabled campaign host handles new social decisions and elapsed time. The separate SQLite simulation is unchanged.

## New in 1.5.4

- Contacts now includes the same public roster, sources, suspected roles, observed appearance, order deadlines, linked history and known connections in both exports. Use the four-tab view to review a relay request. Only a confirmed in-game attempt spends a turn.
- The update stages a copy, restores missing sheet fields from recorded facts, initializes missing appearance records and starts an absent world ledger at the saved minute. The installation receipt lists outstanding profile work. Read [Campaign rebuilds](docs/rebuild.md).
- The [NPC compiler](docs/SGR-NPC-Compiler.html) offers 24 named factions and Unaffiliated. Select Merchants' Guild, The Exiled, Shadow Brokers, Wayfarers' Exchange or Maul's Shadow Collective, or lock one of their unique classes. Existing automatic rolls and the 19 Dispatch doctrines retain their prior pools.
- Four additional characters bring the seed roster to 134. Sera Voss, Zara Ven, Darth Vethis and General Grievous are candidates for era-appropriate scenes. Their inclusion makes no claim about whom the player has met.

### Repository layout

The root holds the game source. In the full project checkout, `gamesave/` holds the rebuilt checkpoint with its matching core, `exports/` holds the standalone Contacts snapshot, and `reference/` holds the DeepSeek comparison material. The complete portable ZIP keeps one copy of the engine inside gamesave/SGR-Core. Treat the saved world as the source of truth. Regenerate the snapshot after gameplay changes.

## Next milestone (historical, superseded)

See [ROADMAP.md](ROADMAP.md) for the 2.0.0 Living Galaxy integration and its release criteria.

## New in 1.5.2

[Contacts](docs/contacts.md) adds searchable overviews, known connections and one-turn comm relay attempts in linked campaigns. [Master NPC Compiler](docs/SGR-NPC-Compiler.html) adds one age-scaled Known contacts field with backstory-driven networks. The optional expanded campaign ships separately. Updating the engine leaves existing history intact.

## New in 1.5.1

* [Story Forge](docs/SGR-Story-Forge.html) links location, character motivation, mission, clues, time pressure, decisions and consequences. [The host guide](docs/story-forge.md) covers snapshot-aware generation and the NPC handoff.
* [Asset Workshop](docs/workshop.md) preserves exact sources, annotated copies, revision history, recipe inputs and contribution stamps. [Combine several skills](examples/workshop.json) or inspect the [Night Freight concept](assets/concept/night-freight.png) and its records under assets/workshop/night-freight.
* [Update game](UPDATE-GAME.md) upgrades 1.5.0 in place with a backup. Player UI and campaign time are unchanged. Keep the core and private asset archive separate.

## New in 1.5.0

* [Portrait Studio](docs/SGR-Portrait-Studio.html) runs offline after extraction. Lock three visual sources out of 88, reroll the rest and export the NPC, original image, source call and prompt. A separate image tool renders new art.
* [Portrait production](docs/portrait-production.md) keeps the original art recipe and creates a single-subject request from the last observed appearance. The game uses the same wardrobe in the NPC sheet and equipped inventory.
* [Living world](docs/living-world.md) resolves funded NPC work, trust, operations, rumors and Gate pressure during folder campaigns. Preview a turn before committing it. Night Freight now starts with two timed developments.
* [Installation](UPDATE-GAME.md) preserves the existing campaign. This release contains source, offline tools and the updater. It contains no personal save or compiled mobile app.

## Continue a folder campaign

SGR 1.4.0 introduced shared narrative saves for Flutter Play and file-enabled chat hosts. The [handoff guide](docs/campaign-persistence.md) covers startup, read-only menus, turn commits, exporting and recovery. This release does not change the SQLite sandbox or the offline Dispatch timeline.

Try **Night Freight** in a fresh folder. A freight car keeps rising with a severed cable, and someone inside a sealed crate has just knocked three times.

```sh
python3 tools/demo_campaign.py /new/path/gamesave
flutter pub get
flutter run --dart-define=SGR_CAMPAIGN_DIR=/new/path/gamesave
```

Use AI Linking & Configuration, then Play / Continue. The folder route handles narrative decisions at the current location. Continue mechanical encounters and travel in the campaign host. For an existing save, skip the demo command and point Play at its own directory. No release contains a personal campaign.

## Shared generators and NPC continuity

Read the [AI generator guide](docs/SGR-AI-Generator-Guide.md) before narrating or modifying a saved character. Reuse an existing ID, preserve established facts, fill missing fields, check the current story and apply only approved updates to the original sheet.

* **Offline Dispatch** works immediately in the included HTML. Land on Dathomir, cycle Enemy type to Force-altered entity, approach the Gate, enter and select Inspect the enemy formation. Use a counter or exploit the formation. After the guardian falls, recover the material once before choosing the expedition outcome. Reports list salvage. The browser and Flutter Dispatch replay their own local command histories. Keep the same build for reproducible replay.
* **Flutter AI Play** uses the same Dart NPC and Gate compilers, with SQLite persistence and on-demand narrator requests. Open a Gate panel to enter and choose duel, engineering or Force. Failures reveal patterns, adding 8 to the next attempt in that phase. Force costs 10 per attempt. The next narrative turn receives the committed result. The room checks are an abstract resolution model. Individual turns, unrestricted travel, full economies and synchronization between modes remain outside this release.
* **Gear Browser generator** sits beside the NPC and Gate compilers: `tools/gear_browser_export.py` regenerates the gear dataset and loot-roll pools (`test/fixtures/gear_browser.v1.json`) from the same pinned sheet export as the gear registry, with `--options`, a seeded `--roll SEED [--tier T] [--pool all|SHEET]` preview and `--check` drift detection. Named/legendary items stay hand-placed and out of every pool, crafting is browsable and never loot, and a roll never touches a save or grants an item.
* **Character creation** preserves custom attributes, paths, backstory and perks. Descriptive gaps can use the NPC compiler for ages 21–120. It awards no inventory, credits or powers. Canon roster records remain authored. Unpromoted local Dispatch contacts retain the separate civic simulation.
* **Compatibility** combines the 0.5.4 character and action work with a native Dart port of the 0.5.3 expanded NPC compiler. The engine supports 27 authored Gate sites, 7 entity types, 10 classifications and E through EX. EX is an explicit generator option. Dispatch keeps its original E through S rank cycle. Chronos tracks attempts, Nexus records links and Nemesis records a target. Other classification effects appear in encounter data and tactics. The 35-section dossier is available from the local tool.
* **Saves** use SQLite schema 3. On launch the game creates the generated tables if absent and retains existing generated NPC rows. Back up any older production save before an upgrade. The bundled preview and examples contain no campaign database or API keys.

## Browser demo

Gate Dispatch is a playable, local text RPG prototype. Open **SGR-Gate-Dispatch.html** in a browser for an immediate run. It works offline and needs no account. If the file viewer only displays a preview, download the HTML and open it in a browser with JavaScript enabled. Browser storage availability depends on the browser and file origin. Moving the file can leave an existing save behind. Start fresh clears the demo in that browser.

## Try a connected story

1. Land on Tatooine. Visit the Dune Sea relay, cover the missing delivery, then offer the mechanic a place on your crew. You can instead leave them at the post, rest, and inspect the ledger. A witness to diverted funds can become a recurring character independently.
2. Study at the local school. Approach a stable E gate. Inspect the crews’ equipment before accepting an offer. Spend focus on dangerous terrain. The guardian has a second phase. Choose whether to honor the contract at extraction.
3. Read Reports & crew. Carry a signed report to the supplier or book passage to Nar Shaddaa to check the news there. Witnesses, confidence and travel time matter.
4. To test a different Order 66 outcome, clear a gate, travel to Felucia, open Timeline lab and advance to Day 94. Return to port and divert the patrol. Advance to the signal and inspect Aayla’s record. Compare with a fresh run without the diversion. Time skips are permanent for that demo.

## Flutter

Windows and Android host projects are included. Use Flutter stable with the platform toolchain. From the extracted root run the following commands.

```
flutter pub get
flutter test
flutter run -d windows
```

For Android select a device from `flutter devices` and replace windows with its ID. Use `flutter build apk --debug` for a test package. Configure your own release signing and application ID before distribution. For Linux-hosted Flutter tests install libsqlite3-dev. Regenerate the HTML using `python3 tools/preview/build.py` with Dart on PATH. For the market baseline run `dart tools/soak.dart`.

Gate dispatch on the Flutter menu stores its own command history in SQLite. The HTML and Flutter saves do not sync. An explicitly linked narrator can decide whether a known local helper merits a continuing role. The screen identifies the contact and district context sent. The offline path needs no provider. Play / Continue uses the seven-step creator and AI narration. It receives civic and schedule guidance but has its own clock and does not consume Gate Dispatch events. Its provider receives character, setting and scene data. Do not submit private information to an untrusted endpoint.

## Scope

Read [implementation notes](docs/dispatch.md) for the coverage, assumptions, test scenarios and open work. The earlier design and milestone notes are historical. No APK, executable, API credentials or personal campaign saves are included.

## Historical notes for 0.5.1
See [milestone notes](docs/narrative-integration.md). Flutter AI play now receives recent committed scene history and rejects unresolved location changes. The offline browser preview was rebuilt for 1.5.1.

## SGR 1.20.3 release verification

Run `flutter test` and `python3 -m unittest discover -s tools -p 'test_*.py'` with Dart on PATH. The update suite tests schema migration, Gate repair, Dispatch replay, repeat installation, rejected conflicts and rollback. To release a build, follow [the version and packaging instructions](UPDATE-GAME.md).

## UI Edit Mode
See [UI Edit Mode](docs/ui-edit-mode.md). Folder configuration and narrator protocol; native folder rendering covers the header, observed portrait, resource meters, actions and registered menu visibility.

### 1.5.3 Seamless Contacts
Offline read-only contact viewer: `python tools/seamless_contacts.py --save /path/gamesave --html /path/contacts.html`. It embeds matching archived portraits and supports local expansion, search and four tabs. Native Flutter and the existing communication workflow are unchanged. Test with `SGR_TEST_SAVE=/path/gamesave python tools/test_seamless_contacts.py` (Playwright and Chromium required).
