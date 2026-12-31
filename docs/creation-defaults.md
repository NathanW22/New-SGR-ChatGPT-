# Creation defaults · A-039

Nathan directive 2026-12-31: default path options, a fixed class roster
with short sweet descriptions, perks specific to class/path
combination, class names as Star Wars equivalents fitting the style.
Fixture: `test/fixtures/creation_defaults.v1.json`
(`creation.defaults.v1`). Sheets canonical: SGR_Paths (11),
SGR_Classes (14), SGR_Perks (243) with CSVs in SGR_CSVs. No engine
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

## Classes (14, renamed to fit)

Groups as Nathan grouped them: frontline 5, stealth 3, support 3,
unique 3. Descriptions are Nathan's short versions verbatim.
Display names are Star Wars equivalents; IDs are stable and the
original-to-display mapping is in the fixture (`name_mapping`) for
Nathan/ChatGPT review:

| Original | Display |
|---|---|
| Berserker | Warpath Marauder |
| Guardian | Bulwark Warden |
| Fighter | Veteran of the Line |
| Jedi Knight | Jedi Knight (canon, kept) |
| Sith Warrior | Sith Warrior (canon, kept) |
| Operative | Veiled Operative |
| Scout | Outer Rim Pathfinder |
| Sentinel | Watchman Sentinel |
| Consular | Voice of the Council |
| Engineer | Gatewright |
| Scholar | Holocron Archivist |
| Just a Girl | Wartime Daughter (name-unlock chassis kept) |
| Force Strider | Strider of the Grey |
| Bounty Hunter | Bounty Hunter (canon, kept) |

Each class maps to existing careers (26), starting-kit affinities
(START- IDs) and ability affinities (FRC- IDs) from the canonical
tables. No new items invented.

## Perks by combination (243)

Perk pools are specific to class/path combination:

- 56 class perks (4 per class, class-only)
- 33 path perks (3 per path, path-only)
- 154 signature perks — exactly one per 14 x 11 combination,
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
