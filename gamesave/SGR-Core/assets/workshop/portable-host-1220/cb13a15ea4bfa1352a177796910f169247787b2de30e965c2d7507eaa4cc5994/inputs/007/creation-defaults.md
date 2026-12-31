# Creation defaults · A-039

Nathan directive 2026-12-31: default path options, a fixed class roster
with short sweet descriptions, perks specific to class/path
combination. Correction same day: Nathan rejected renamed class
display names — class names are his verbatim list, no renaming; the
former Force Strider slot is Grey Jedi and Dark Jedi is added (15
classes). Fixture: `test/fixtures/creation_defaults.v1.json`
(`creation.defaults.v1`). Sheets canonical: SGR_Paths (11),
SGR_Classes (15), SGR_Perks (258) with CSVs in SGR_CSVs. No engine
code reads this yet; creation UI wiring is LENGTH.

## Audit baseline

`lib/creator.dart` is free text end to end: two paths, class, custom
perks, free-text attributes. No defaults, no perk pools, no class
roster. Engine attributes (`lib/core/character_mechanics.dart`):
strength, agility, endurance, reflexes, intelligence, perception,
willpower, charisma, engineering, force sensitivity, force control,
combat aptitude. Careers 26 paths, traits 80 cards / 12 backgrounds,
starting kits 48 — all referenced, none duplicated.

## Paths (11, modifiers hidden)

Violence, Social, Mystery, Chaos, Power, Roleplay, Stealth,
Codebreaker, Balance, Scholar, Chosen One. Each carries Nathan's
hidden stat modifiers exactly as specified (Chosen One includes the
empathy cost). **The buffs and debuffs are hidden from the user**:
never in the creation UI, character sheet, narration, or narrator
brief numbers. The validator scans every player-facing string
(name/flavour/description/perk text) for digits and stat codes;
modifiers live only in `hidden_modifiers` / the sheet
`HiddenModifiers` column with `ModifiersVisible=false`.

Stat reconciliation: CHA is explicit charisma (SEN no longer carries
charisma, superseding the A-033 note); SEN maps to perception; FRC
maps to force sensitivity (force control unchanged); WILL maps to
willpower; EMP (empathy) and LUK (luck) are proposed hidden stats
with no engine attribute yet — adding them is LENGTH, flagged for
ChatGPT/Nathan.

## Classes (15, Nathan verbatim)

Groups: frontline 6, stealth 3, support 3, unique 3. Names and short
descriptions are Nathan's verbatim (2026-12-31 correction); no renamed
display names anywhere. IDs are stable (CLS-01..CLS-14 keep theirs,
Dark Jedi mints CLS-15); rows stay in ID order in sheet/fixture and
`class_display_order` carries Nathan's list order for the creator UI:

| ID | Class | Group | Description |
|---|---|---|---|
| CLS-01 | Berserker | frontline | Raging storm. Demolish everything. |
| CLS-02 | Guardian | frontline | Living wall. Protect others. |
| CLS-03 | Fighter | frontline | Adaptable warrior. |
| CLS-06 | Operative | stealth | Silent death. |
| CLS-07 | Scout | stealth | Always one step ahead. |
| CLS-08 | Sentinel | stealth | Nothing escapes notice. |
| CLS-09 | Consular | support | Force is your ally. |
| CLS-10 | Engineer | support | Tech serves you. |
| CLS-11 | Scholar | support | Ancient secrets. |
| CLS-12 | Just a Girl | unique | Special (name unlock) |
| CLS-13 | Grey Jedi | unique | Walk between light and dark |
| CLS-15 | Dark Jedi | frontline | Power without masters. (proposed, pending Nathan confirmation) |
| CLS-04 | Jedi Knight | frontline | Honor and blade. |
| CLS-05 | Sith Warrior | frontline | Strength through power. |
| CLS-14 | Bounty Hunter | unique | Track and capture. Profit from chaos. |

Dark Jedi maps to independent_force_adept + sith_collective careers,
START-EXIL-1 / START-SITH-1 kit affinities and FRC-0007 / FRC-0024 /
FRC-0023 ability affinities (masterless fallen duelist, distinct from
Sith Warrior's order-bound kit). Grey Jedi keeps the CLS-13 career,
kit and ability affinities and its signature perks, now under the
Grey Jedi name. Each class maps to existing careers (26), starting-kit
affinities (START- IDs) and ability affinities (FRC- IDs) from the
canonical tables. No new items invented.

## Perks by combination (258)

Perk pools are specific to class/path combination:

- 60 class perks (4 per class, class-only)
- 33 path perks (3 per path, path-only)
- 165 signature perks — exactly one per 15 x 11 combination,
  combination-only, authored per pairing

At creation the offered pool is 8: the combination signature + 4
class + 3 path; choose 2. Every perk carries hidden stat modifiers
(same hiding rule as paths; name and flavour shown, numbers never)
and an effect-token identity line. Nathan's 10 exemplars are placed
as signature perks at their fitting combinations (Devourer's
Insight, Shadow Codex, Predator's Silence, Iron Will of the Void,
Blood Lore, Holocron Thief, Echo Eater, Silent Execution, Forbidden
Scholar, Starkiller's Mark) with his modifiers exact. Dark-leaning
signatures carry a hidden corruption-risk token integrating the
A-026 artifact corruption system (provenance/witnessed rules still
govern gain; the token is a risk flag, not automatic corruption).

Perks grant approaches/effect tokens, not percent discounts: trait
points and Nathan's approved 25 percent cap are untouched. Re-pick
follows trait respec routes (A-035); changing class or path
re-derives the signature perk.

## Wiring spec (ChatGPT LENGTH)

1. Creator flow unchanged (Nathan 2026-12-31): same steps, same
   order — only the data to choose from is tweaked. Path/class/perk
   steps offer the supplied defaults (name + flavour/description
   only) and always a custom free-text option at every choice point.
   Engine maps custom text to the nearest profile with inferred
   hidden modifiers bounded by the same caps; the narrator AI molds
   the story around custom choices via identity tags in context
   assembly (honor the concept, never display inferred numbers,
   never PC speech). Custom never breaks validator/canon locks;
   custom perks bounded to the combination power budget. Six
   custom-option cases (CUST-01..06) pin the bounds.
2. Apply hidden modifiers engine-side at compile
   (`CharacterMechanics.compile` seam); add EMP/LUK hidden stats or
   map them per Nathan's call; never serialize modifiers into
   player-facing profile JSON or narrator briefs.
3. Perk step: offer the 8-pool for the chosen combination, record
   2 chosen perk IDs; resolve effect tokens in check domains.
4. Sheet-to-fixture regeneration for SGR_Paths/SGR_Classes/SGR_Perks
   alongside the A-038 manifest (37 sheets now).

## Read-only integration in 1.22.0

From a complete game, send `{}` to `python3 -B SGR.py generate --creation` for the ID menu or supply the following input.

`{"classId":"CLS-15","pathId":"PTH-08","secondaryPathId":"PTH-02"}`

The primary path supplies three choices, the class supplies four and their combination supplies one signature. Optionally pass `picks` as two distinct IDs from that response. The secondary path remains descriptive. The existing creator keeps both paths and its free-text options. No purchase, automatic stat grant, corruption, appointment, rank or perk is committed here.

## How to use the generators

In the seven-step character creator, use the dropdown on either path and on class or type a custom entry. Choosing a listed first path and class offers eight specialty suggestions. Custom entries, original stats and player-authored abilities are preserved. The second path supplies identity without stacking a duplicate bonus.

In the offline NPC compiler, occupation is the in-world job. Class is the play style. Choose a faction or occupation first to narrow compatible classes. Select a class and primary path to unlock both specialty lists. A star marks their unique combination. View Progression or export the complete sheet. Existing jobs and faction traditions remain on the sheet alongside the new fields.

In an engine request, set only known locks. For example, send this to `python3 -B SGR.py generate --engine` privately.

`{"day":1,"turn":1,"hour":9,"request":{"locationId":"LOC005","npcRequests":[{"reason":"Inspect a damaged survey beacon","locks":{"classId":"CLS-10","pathId":"PTH-08","secondaryPathId":"PTH-03"}}]}}`

Use `class` for the occupation, `classId` for the compatible archetype, `pathId` and `secondaryPathId` for distinct paths, and optionally `perkId` and `secondPerkId`. A signature lock pins its required class and primary path. Incompatible requests fail before generation. If unlocked, the engine prioritizes an exact role match, rolls from compatible alternatives and favors three thematic primary paths per class. It selects a signature and a distinct companion specialty by default. These are descriptive preferences. Keep the existing generic perk separate. A signed-off repair retains established locks. Public scene views omit the private selection.

The v1 role table in `skills/class_roles_122.json` contains one row per class. Columns are class ID, three pipe-separated preferred path IDs and compatible occupation names. FV001 and FV002 refer to the existing positions pinned by the vocabulary fixture. The same deterministic compiler runs before inventory for sentient Gate inhabitants, including bosses. It keeps the encounter's job, faction, rank, hazard, equipment and combat resolver intact. Constructs and non-person encounters do not acquire these profiles. A saved character retains existing data. Only missing fields are eligible for repair. No automatic perk effects, new loot or hidden stat changes follow from these labels.

Reproduce with `python3 -B skills/class_options_122.py --verify`. The compiler joins all four fixtures by stable identity and publishes only IDs, names, occupation links, path preferences and perk membership. Tests cover 165 pairings. Keep pay bands, new jobs, hidden modifiers, career progression and equipment provisional. The frozen nine-sheet export remains authoritative for this version. Six stealth/support examples and one unique-class example used unavailable IDs. Six frontline examples referenced named gear. The reviewed replacements use existing unnamed items at the same tier. Preserve the PR history for comparison before any later re-pin.
