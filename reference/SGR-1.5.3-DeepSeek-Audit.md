# Star Gate Runner 1.5.3 compared with DeepSeek Golden Seed v3.0

**Finding** — SGR has solid campaign storage, world simulation and generation tools. The largest missing system is the ongoing story director that decides which established events, promises and character motives should matter next. The second major gap is the connection between player actions, mechanical consequences and long-term progression in the same campaign.

The comparison covers all 29 numbered sections of the supplied DeepSeek rulebook and the available appendix. DeepSeek is a design document. It does not demonstrate that those systems ran in an earlier build. “Missing” means I found no implementation or equivalent host workflow in the supplied 1.5.3 release. A narrator may still improvise similar behavior. File paths below refer to the root of the supplied ZIP.

## What to address first

1. **Fix the two Contacts views.** Give them the same player-visible records, evidence labels, conversation history and known connections. Keep browsing free. Require confirmation for an actual relay.
2. **Preserve what happened and who learned it.** Add stable IDs for witnessed events, promises, reports and channel outcomes. Connect these records to the existing turn transaction. A queued message cannot establish receipt.
3. **Let the story respond.** Use those records to select callbacks, changes of agenda, pacing, recurring details and six grounded suggestions. Retain the player's unrestricted seventh choice. Recompute the forecast when choices change the situation. Never commit a forecast as history.
4. **Connect progression and mechanics.** Give the same save an XP ledger, spendable AP, equipment effects, real time costs and a consistent conflict resolver. Apply rewards exactly once, even after a retry.
5. **Expand the galaxy.** Add political leverage, ship and crew progression, main-arc milestones and character succession after resolving the rule conflicts below.

### What this would change in play

Suppose you ask a dispatcher to watch a berth and promise to call back before a freighter leaves. SGR can log the relay attempt and advance a timed operation. The missing part is determining whether the dispatcher received it, what they actually learned, whether you kept your word and how their next offer changes. A second NPC should learn about it only through a witness or report. That chain should survive a save reload, a new chat and a change of narrator.

## Reproduced issues in 1.5.3

| Finding | Evidence and effect |
|---|---|
| Public contacts can disappear | The bundled Night Freight demo creates Rin with a public name and role. The Python offline viewer returned **0 contacts**. Its inclusion rule at `tools/seamless_contacts.py` lines 13–17 requires a legacy ID, a populated public contact block or an explicit known flag. The Dart rule at `lib/core/contact_book.dart` lines 158–170 accepts public names and roles. |
| The History tab can miss conversations | In a disposable demo copy I added a public contact block and a visible event linked by contact ID. The exporter returned Rin with an empty history. It reads events inside the public block but skips the campaign's linked event log. The Dart implementation reads both at lines 291–329. |
| Evidence and comms differ across views | The seamless template merges facts, operations and leads under Overview without a separate uncertainty heading. It does not show the discovered network or a relay action. The alternate HTML exporter and Flutter have that functionality. The new view is intentionally read-only. Keep that protection and provide a clear route to confirmed gameplay actions. See `tools/preview/seamless_contacts.html`, `tools/preview/contacts.html`, `lib/contacts.dart` and `lib/core/relay.dart`. |
| Release instructions disagree | The manifest, runtime, updater and package version agree on 1.5.3. The README heading and Dispatch source template still say 1.5.2. The shipped Dispatch HTML says 1.5.3. Rebuilding from the old template can fail the packager's version check. The small-update example in `UPDATE-GAME.md` repeats 1.5.3. Its own increment rule gives 1.5.4. |

## Section-by-section comparison

**Partial** means there is relevant behavior but a substantial piece is absent or confined to another mode. **Different** means SGR made an alternative design choice. **Missing** means the specific engine feature was not found. These labels measure coverage of the requested behavior, not overall quality.

### Foundations

| DeepSeek section | Finding | Evidence in SGR and remaining work |
|---|---|---|
| §0 XP and leveling | Partial | Dispatch awards Gate XP and shares it with crew. The linked campaign lacks a general ledger spanning combat, social victories, quests, Force mastery and other actions, level thresholds and AP. See `lib/core/front.dart` lines 264–295 and `lib/core/gate_actions.dart`. |
| §1 Creation and intro | Partial | A seven-step creator, paths, authored backstory, perks and gap filling exist. Missing are the opening plan with faction pressure, NPC, first obligation, recurring detail and complication, the starting playstyle estimate, and cross-character introductions. SQLite uses a timestamp-based ID. See `lib/creator.dart`, `lib/character_profile.dart`, `lib/core/generation.dart` and `lib/store.dart` lines 291–292. |
| §2 Stats, resources and crafting | Different / partial | Main character mechanics use 1–100 attributes. Some Dispatch contacts use DeepSeek-like HP, stamina and Force formulas. Missing as a unified player system are starting loadouts, trauma, fatigue, wanted and corruption thresholds, rest quality, recipes, maintenance and upgrades. See `lib/core/character_mechanics.dart` and `lib/core/life.dart` lines 129–155. |

### Golden Seed and story continuity

| DeepSeek section | Finding | Evidence in SGR and remaining work |
|---|---|---|
| §3 Seed architecture | Missing | NPCs, Gates and Story Forge accept deterministic seeds. The save lacks the combined decision, scene, system, character and faction state, drift counters and five-scene forecast. A save checksum verifies integrity. It does not select the next scene. See `tools/campaign_save.py` and `lib/core/story_forge.dart`. |
| §4 Commit cycle | Partial | A strong existing foundation includes a single writer, preview, revision checks, retry handling and atomic commit. Missing is an ordered story update across all five categories with promises, motives and pacing in the same transaction. See `tools/campaign_save.py` lines 80–135 and `lib/core/campaign_folder.dart` lines 159–254. |
| §5 Presentation and review | Partial | SQLite retains scenes and actions. Story plans and assets can be archived. No uniform record ties every displayed set of options to its selected slot, rule codes and prose, with a human-reviewed path into reusable presets. See `lib/store.dart`, `tools/story_capture.py` and `tools/asset_skills.py`. |
| §6 Scene combinations | Partial | Story Forge offers seeded situations, pressures, choices, clues and possible outcomes. Missing are save-wide eligibility checks, weighted selection by arc, no-repeat tracking, fallback rules and a validated combination library. See `lib/core/story_forge.dart` lines 97–159 and `lib/core/story_bank.dart`. |
| §7 Arc state | Missing | No saved Calm → Build → Peak → Breather → Aftermath model that changes available scenes, tone and thresholds. Story Forge pace controls a proposed time interval. |
| §8 Divergence | Missing | Individual actions and timeline interventions can change outcomes. No general Local, Route or Bedrock classification selectively rebuilds future scenes. See `lib/core/routes.dart` and `lib/core/front.dart`. |
| §9 Agendas and bounded memory | Partial | NPC objectives, schedules, history, known contacts and observed reports exist. Missing are explicit agenda transitions and a per-NPC 32-event memory used to choose behavior. The native folder narrator receives up to 12 recent visible events. See `lib/core/campaign_play.dart` lines 134–179, `lib/core/contact_web.dart`, `lib/core/life.dart` and `tools/world_sim.py`. |
| §10 Promises and motifs | Missing | Timed work, orders and portrait history provide useful inputs. No shared obligation lifecycle or recurring story-detail registry drives scene selection. Contact web “motifs” are keywords for finding social circles. |
| §11 Intent | Missing | A single action can have an approach. No saved eight-decision window measures aggression, curiosity, loyalty, commerce and caution. See `lib/core/story_forge.dart` lines 133–150. |
| §12 Continuity residue | Missing | Recent prose can remind the narrator of the last scene. No explicit carryover mechanism makes a detail affect the next scene and expire unless renewed. |
| §13 Character voices | Partial | The roster, NPC compiler and Story Forge contain voice descriptions. Speaker-specific delivery is not consistently looked up and supplied during dialogue in linked Play. See `assets/seed.json`, `lib/core/npc_compiler.dart` and `lib/core/campaign_play.dart`. |
| §14 Opening variety | Missing | Generation tests exist. No test runs 20 plans per legal path/class pair and checks variation in at least three of five opening dimensions. See `test/generation_test.dart` and `test/story_forge_test.dart`. |

### Gameplay systems

| DeepSeek section | Finding | Evidence in SGR and remaining work |
|---|---|---|
| §15 Combat and suggestions | Partial | Six distinct suggestions and custom input exist. The combat lab has opposed strikes, limb loss and lethal saber hits. Gate rooms use abstract checks. Missing are unified initiative, action, bonus action, movement, reactions, combat styles, effects, revival rules and validation that suggestions fit actual equipment and terrain. See `lib/core/expedition.dart`, `lib/core/gate_actions.dart`, `lib/narrator.dart` and `lib/play.dart` lines 402–424. |
| §16 Force | Partial | Force checks can cost 10 FP. Missing are the individual power costs and effects, cooldowns, philosophy specializations, bonds and nexus attunement. See `lib/core/action_resolution.dart` and `lib/core/character_mechanics.dart`. |
| §17 Gear | Partial | NPCs have contextual inventory, ownership and condition. Gates track salvage and prevent duplicate recovery. Player equipment slots, set bonuses, crystal customization and a complete gear effect system are incomplete. See `lib/core/npc_compiler.dart`, `lib/core/inhabitants.dart` and `lib/core/gate_actions.dart`. |
| §18 Economy | Partial | Dispatch models trade, prices, wages, taxes and corruption. Folder campaigns have funded jobs. Missing are player store loyalty, income properties and the six-level wanted/bounty response. See `lib/core/network.dart` and `tools/world_sim.py`. |
| §19 Factions and intrigue | Partial | Faction doctrine, bids, reputation and civilian networks exist. Missing are a spendable influence economy, leverage from secrets, political sessions, coalition voting, immunity, espionage outcomes and periodic alliance changes. See `lib/core/factions.dart` and `lib/core/network.dart`. |
| §20 Gates | Different / partial | Keep the existing EX rank, location-specific populations, guardians, loadouts and persistent rooms. Missing are the specified entry ladder based on levels, previous clears, endorsements and council approval, plus the exact red-Gate rules. Dispatch doubles night XP. DeepSeek specifies a 40% increase. See `lib/core/gate.dart` lines 146–155, `lib/core/inhabitants.dart` lines 151–163 and `lib/core/gate_actions.dart` lines 6–18. |
| §21 Main story | Partial | Dispatch has a Wound value, Day 100 signal and targeted interventions. No complete five-chapter, 100-quest campaign, general acceleration/delay rules or recurring post-purge crises were found. DeepSeek outlines the arc but does not supply 100 complete quests. See `lib/universe.dart`, `lib/core/routes.dart`, `lib/core/front.dart` and `lib/core/network.dart`. |
| §22 Ships, crew and companions | Partial | Dispatch has passage, recruitment, crew and shared rewards. Missing are ship-specific travel, upgrades, jump encounters, 5×5 ship combat, station assignment, subsystem damage, boarding, mutiny and the full companion progression system. See `docs/dispatch.md` and `lib/core/front.dart`. |

### Persistence, commands and progression

| DeepSeek section | Finding | Evidence in SGR and remaining work |
|---|---|---|
| §23 Memory | Partial | Persistent records cover many early memory groups. Missing are structured playstyle and feature histories, rankings, economic portfolios and especially G15–G18 for arc state, promises, motifs and intent. Keep per-turn saves. See `tools/campaign_save.py` and `tools/campaign_handoff.py`. |
| §24 Commands | Different / partial | Native folder menus include /menu, /save, /character, /inventory, /missions, /contacts, /intel, /galaxy and /history. The /save menu displays a checkpoint. Missing commands include /goldenseed, /divergence, /presentations, /harvest, /simulatefight and both ranking views. See `lib/core/campaign_play.dart` lines 8–81. |
| §25 Character succession, conversations and rumors | Partial | Saves, identity matching, rumors, conditional cross-universe overlap and local communication attempts exist. Missing are Drive-based character discovery, converting a former PC into an ongoing NPC, prorated inheritance, automatic conversation retrieval by NPC ID, and periodic unresolved-thread reviews. See `lib/intersections.dart`, `lib/core/relay.dart`, `tools/world_sim.py` and `docs/campaign-persistence.md`. |
| §26 Difficulty and pacing | Partial | Per-check difficulty, Gate pressure and Story Forge pace exist. No campaign-wide difficulty modes, automatic pacing by context or complete power-gap curves. See `lib/core/action_resolution.dart` and `lib/core/gate_actions.dart`. |
| §27 Rankings | Missing | No dynamic power and social ranking calculation, role-based ceilings and challenger events tied to major victories or reputation changes. NPC level, faction standing and Gate rank are separate concepts. |
| §28 AP and loot | Missing | No integrated milestone AP awards, spend/bank flow, fifth-level crates, tenth-level abilities and corresponding once-only reward history. Dispatch XP and item salvage are reusable foundations. |

## Content differences worth reviewing

- **Factions.** DeepSeek lists 20. The current compiler has 19 named factions plus Unaffiliated. Merchants' Guild, The Exiled, Shadow Brokers, Wayfarers' Exchange and Maul's Shadow Collective lack separate compiler entries. Maul's roster role mentions the Collective. Confirm whether The Hollow and The Hollow Veil are meant to be the same group. Preserve the existing Separatist Alliance, Hutt Cartel, Black Sun and Corporate Sector entries.
- **Main-arc characters.** Kael Dorvan and Darth Noctis are present. Sera Voss, Zara Ven, Darth Vethis and General Grievous have no matching named entries in the 130-row seed roster. None of the 19 Appendix A sample names matched a complete seed-roster name. The samples are optional examples. Confirm aliases and campaign compatibility before adding anyone.
- **Missing source material.** The document ends at Appendix A, NPC10019. It lists B–P but omits their contents, including the opening template, save format examples, preset review procedure and full Noctis profile. Those details cannot be checked from this attachment.

## Rules that need a design decision

| Topic | Conflict or ambiguity | Recommendation |
|---|---|---|
| Order 66 | The summary requires inevitability. §21 allows prevention. | Preserve the current Day 100 anchor and intervention outcomes by default. Treat prevention as an explicit alternate campaign setting. |
| Force capacity | The summary uses twice FRC. §2 uses three times FRC. The current player profile uses a different scale. | Keep existing resources unchanged until a conversion is tested. |
| XP and power gap | §§0 and 20 use a ×50 gap term. §26 uses ×100. Its 5,000 effective-gap cap also makes the higher bands unreachable if applied first. | Choose one authoritative reward rule, then test boundary values and retry behavior. |
| Saves | The opening specifies JSONL, §25 also describes JSON slots and Drive. SGR has verified folder snapshots and a separate SQLite mode. | Extend the existing save format. Keep import/export and optional cloud sync separate from commits. |
| Divergence | §8 marks its thresholds as examples. | Tune against real play logs before enabling route changes. |

## Verification and scope

I verified all 589 indexed file hashes and the release manifest, audited 37 archived asset records and rebuilt a temporary package successfully from the shipped files. Thirty selected Python tests passed across the world simulation, appearance, save handoff and asset archive. The contact checks used disposable Night Freight data. The exporter left the campaign snapshot unchanged. I reviewed the Dart, Flutter and HTML source. Dart and Flutter were unavailable and the Chromium launcher lacked its browser binary, so I did not run the native suite or a browser interaction test. I made no changes to either supplied file or any live campaign.
