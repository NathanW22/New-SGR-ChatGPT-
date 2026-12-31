# Authoring SGR data

> Stamp: last reviewed against main 1.23.0+46 (9fa5cbe), 2026-12-31.

Skeleton for contributors adding rows to SGR's data tables. It records the
tables Meta (Muse) added or filled, their shapes, and the rules that keep
them loadable. Systems owned by the game side are stubbed at the end:
their contracts are defined by their owning code and docs, not here.
When this page and the code disagree, the code and
`tools/cross_reference.py` win; fix this page in the same PR.

Read first: [ROADMAP.md](../ROADMAP.md),
[parallel development](parallel-development.md),
[merge policy](merge-policy.md).

## The rules that apply to every table

1. **Extend data in its owning table.** Never add a second truth for
   balances, deadlines, relationships or transit. If a fact already has
   a home, the new row references it by stable ID or exact name.
2. **Fixture before wiring.** Provisional data for a system whose
   receiving code does not exist yet stays in a test fixture
   (`test/fixtures/`) until the owning interface lands. Confirm the
   owning interface before implementing a dependent feature.
3. **Uniform rows.** Scripts auto-load these tables. Every row follows
   the same per-column pattern: same field set, same value shapes, no
   free-text where a token belongs. A row that needs a special case is
   a schema change, not a data row.
4. **Stable IDs, never reused.** IDs are never renumbered or recycled,
   even when a row is retired. Cross-references use IDs, not display
   names, wherever an ID exists.
5. **Sibling rows travel together.** Several tables join against each
   other; adding to one side without the other fails the validator
   (see the sibling table below).
6. **Deterministic draws shift when pools grow.** Adding a value to a
   drawn pool changes which value existing seeds select. Append new
   values; never reorder or insert. Batch pool growth with a version
   bump and preserve already-committed records (Gate records, pending
   incidents, saved choices) as authored.
7. **Canon locks.** The Force, never magic. No character is labelled
   with a Sith identity the story has not established. Named canon
   items exist once, at the top tier. Corruption follows provenance
   (source, previous owner, crafter intent), never faction template.
   No source game or show titles in data. Hidden places stay hidden:
   narrator guidance never routes to them.

## Owning-table map

| Table | Home | Shape | Rows today |
| --- | --- | --- | --- |
| Gear registry | `assets/gear_registry.json` | name → row (below) | 396 |
| Gate loot pools | `assets/gate_loot_pools.json` | rank → role → weighted names | 35 pools |
| Gear browser dataset | `test/fixtures/gear_browser.v1.json` | sheet → verbatim rows + loot pools (below) | per stamp |
| Seed roster + locations | `assets/seed.json` | `npcs[]`, `locations[]` | 211 / 34 |
| Faction signature catalog | `tools/faction_gear.py` | faction → 5 desk items | 24 × 5 |
| Story bank | `lib/core/story_bank.dart` | case key → case row | 36 |
| Story forge pools | `lib/core/story_forge.dart` | `storyLocks` + text maps | see below |
| Narrator cards | `lib/core/narrative_context.dart` | faction/location → card | 24 + 34 |
| Gate variety pools | `lib/core/gate.dart`, `lib/core/inhabitants.dart` | laws / traits / forms | 18 / 12 / 10 |
| Faction kits | `lib/core/npc_catalog.dart` | faction → 5 item names | 24 × 5 |
| Progression beats | `tools/progression.py` `BEATS` | stat → beat text | 12 |
| Flight incidents | `tools/flight.py` `INCIDENTS` | name → prose, draw edges | 12 |
| Pressure fixtures | `test/fixtures/pressure_cases.json` | case → snapshot + expect | 8 |
| Artifact roster (fixture) | `test/fixtures/artifact_provenance.v2.json` + SGR_Sith_Artifacts sheet schema v3 | provenance rows, 1-2 buffs, corruption rate | 75 |
| Artifact corruption (fixture) | `test/fixtures/artifact_corruption.v1.json` | profiles, thresholds, portrait stages, reaction matrix, aura | 75 / 6 / 120 cells |
| Intel cases | `assets/intel_cases.json` + `tools/intel.py` `PLACES` | theme → case row, stage → officer; zone → place aliases | 33 cases (27 zoned / 6 any) / 26 zones / 8 officers |
| Region lanes | `tools/regions.py` | lane → tool, goods, warning, resolution | 6 lanes × 3 goods |
| Journey projects | `tools/journeys.py` | role keywords → project, title | 6 tracks |
| Gate sites | `lib/core/sites.dart` `sites` | LOC → theme, territory, rooms, foes, hazards, boss, material, relic | 27 of 34 locations |
| Civic polities | `lib/core/civic.dart` `civic` | LOC number → government, chamber, partners, rivals, market, post, college, issue, trade | 27 of 34 locations |
| Commerce network | `lib/core/network.dart` `commerce` | LOC number → (good, supplier LOC number); keys must equal site/civic keys | 27 rows |
| Faction doctrine | `lib/core/factions.dart` `factions` | faction code → `Doctrine` (name, motive, profit, prestige, order, …) | 24 factions |
| Public events | `assets/public_events.json` | `public_event.v1` rows: site, warning, duration, trace, sign, active, aftermath, option, minutes, item, result | 4 of 32 target (D-012) |
| Career exercises | `assets/career_exercises.json` | `career.exercises.v1` rows: id, aim, 3 steps, tags | 12 rows |
| Ambitions | `tools/ambitions.py` `PATHS` | aim → practice steps (live owner of career aims) | 12 aims |
| Contact circles | `lib/core/contact_web.dart` `ContactWeb.pools` | circle → occupation classes | 7 circles × 8 classes |
| Vocabulary + secrecy | `docs/vocabulary.md` | tier ladders, prefixes, location types, secrecy surfaces | 28 prefixes, 10 types |
| Canonical content sheets | Google Sheets SGR/Spreadsheets + SGR_CSVs | one flat tab per domain, ID first / Name second | 37 sheets (A-038 + A-039 paths/classes/perks) |
| Table manifest | `test/fixtures/table_manifest.v1.json` | domain -> canonical home, sheet ID/tab/row floor/CSV ID, sync direction | 90 domains |
| Class TLC, unique group | `test/fixtures/class_unique_tlc.v1.json` | class -> ranks/specializations/jobs/cards/combos/traits/rivals (CLS-12/13/15) | 3 classes, 36 jobs |

Counts are a snapshot at the stamp above, for orientation; the
validator enforces floors and joins, not these exact numbers.
Vocabulary (tier ladders, ID prefixes, location types, secrecy
surfaces) lives in [vocabulary.md](vocabulary.md).

## Schemas

### Gear registry (`assets/gear_registry.json`)

Generated from the canonical gear sheets; the sheets stay canonical and
the JSON is a generated registry (see [gear import](gear-import.md)).
Top level: `meta` (provenance, bonus ladder, dropped duplicates) and
`gear`, a name-keyed map. Item identity in the game is the exact name
string, so names are unique and duplicate generic names cannot coexist.

Row fields: `id` (sheet ID, traceability), `slot`, `effect`, `bonus`
(the three engine fields), `tier` (E–S), `rarity`, `grade`, `named`
(bool), `tags`, `buff`, `lore`, `description`, plus `damage`,
`weapon_class`, `off_eligible`, `two_handed` on weapons and
`armor_value` on armor. Bonus follows the tier ladder E2 D3 C4 B6 A9
S12, with named items +3. Effects are one of `saber`, `blaster`,
`armor`, `aim`, `duel`, `force`, `social`, `engineering`. A refresh
regenerates the whole file from the sheets and records the generator
and input versions in `meta`; never hand-edit single rows. The clean10 pin holds 95 ability rows. Its five historical artifact samples remain separate from the 75-row provenance fixture; schema v3 buffs/corruption rates await the next pinned export revision. Use the verified stamp with each import. No artifact grants are active.

### Gate loot pools (`assets/gate_loot_pools.json`)

`pools[rank][role]` is a list of `{name, weight}`; ranks E–EX, roles
Anchor/Hunter/Control/Elite/Guardian. Policy: low ranks draw broad
generic pools, high ranks draw specialized gear, and named/legendary
items are excluded from every pool (hand-placed only). Every name must
resolve in the gear registry. Regenerated with the registry, never
hand-edited.

### Gear browser dataset (`test/fixtures/gear_browser.v1.json`)

Generated by `tools/gear_browser_export.py` (A-024) from the same
pinned sheet export as the registry and gate loot pools, beside the
NPC/Gate generator (`tools/generate.dart`); the sheets stay canonical
and this fixture is a derivative, never a second truth. Top level:
`schema` (`gear.browser.v1`), `meta` (generator/input provenance and
the loot policy), `counts` (per-sheet rows from the stamp, pool
sizes, named excluded), `sheets` (verbatim row dicts for every sheet
in the pin, crafting included, in export order) and `loot_roll`
(`default`/`by_tier`/`by_sheet` pools of `{sheet, id}` entries
resolving into `sheets`). Named/legendary rows are excluded from
every pool (hand-placed, as in the gate loot pools) and crafting
recipes, abilities and artifact samples are searchable only. The portable host reads the verified sheets for previews. The packaged fixture is a reproducibility check. A refresh regenerates the whole file from the
pin; never hand-edit rows or pools.

### Seed roster and locations (`assets/seed.json`)

NPC row: `npc_id`, `name`, `species`, `role`, `loc_id`, `faction_id`,
`dialogue_voice`, `key_traits` — all filled, no empty strings.
`faction_id` is a catalog faction code (or a deliberately recorded
exception); `loc_id` is a seed location. Location row: `location_id`,
`name`, `type`, `key_lore_notes` (substantive prose, at least 150
characters, unique per location). Deliberately ambiguous identities
stay ambiguous: do not invent a species or home to fill a cell — the
validator waiver list records those decisions.

### Faction signature catalog (`tools/faction_gear.py`)

Each of the 24 catalog factions owns five desk items
(name, slot, effect, bonus, price, minimum standing), distinct across
the whole catalog and distinct from the generic registry. Desk items
are bought or granted through faction standing; they do not enter Gate
loot pools. Generic desk stock lives in `tools/factions.py` `STOCK`
and must resolve to a real gear row. In 1.12.0 the shared shelf has 16 entries. The 10 progression skills cover the four check domains plus aim and armor. A learned skill cannot stand in for an equipped weapon.

Before adding a seed identity, check SPECIES_REVIEW against the compiler catalog. Keep distinct species and provenance qualifiers separate. Use PLACE_LABELS for reviewed regions and generic approaches. Corellia is LOC034. The three ARC species are reviewed and the waiver list is empty.

### Story bank (`lib/core/story_bank.dart`)

One case binds locations, evidence, pressure and repercussions. Fields:
`title`, `locations` (2, `Place · spot` form; the head must be a seed
location, reviewed place label or waived place), `details` (3), `beat`, `object`, `actor`,
`line`, `goal`, `tests` (2), `truths` (2), `faction`, `stages` (3),
`fallback`, `reward`, `actions` (6, each `attempt|cost`). A named
actor carries `actorClass`/`actorFaction` naming a real catalog class
of that faction; a class actor must be a NONE catalog class. Roster
actors also appear in `storyRoster` in `story_forge.dart`, keyed by
case, valued by `npc_id`.

### Story forge pools (`lib/core/story_forge.dart`)

`storyLocks` holds the drawable values per field. `pace`, `voice`,
`motive` and `complication` are flavour pools (8 values each, append
only) and must stay in lockstep with their text maps: `motives`,
`voices`, `costs`, and the pace stage-clock minutes in `forge()`. A
lock value without its map row ships a null or crashes the forge; the
validator checks the join. `approach` stays exactly six today — it
indexes each case's six actions and the six resolution checks, so
widening it is a schema change owned by the game side. The polish
fixture stages four additions (6→10) as the alternative; the choice is
an open Nathan/ChatGPT call recorded in `polish_pack.json`
(`forge_approach_decision`), and the validator accepts either state. `case` values equal the
story bank keys, and `environment()` must infer every case from its
authored places (a place authored by two cases may infer either).

### Narrator cards (`lib/core/narrative_context.dart`)

`factionCards` covers every catalog faction except NONE;
`locationCards` covers every seed location. Cards are at least 100
characters of narrator guidance, obey the canon locks, and hidden
locations carry explicit secrecy guidance without routing details.
Cards ship as a pair and must stay wired into scene generation.

### Gate variety pools

`gateLaws` (name → law text), `guardianTraits`, `relicForms`: distinct,
well-shaped entries at or above their shipped floors. Laws the engine
special-cases must remain in the pool, and every law must stay
reachable from the narrator options list. Growth shifts deterministic
Gate draws; see rule 6.

### Faction kits (`lib/core/npc_catalog.dart`)

Five item names per faction, drawn for generated NPCs. Kit items are
generic tier E–C registry rows or engine gear — never named items —
and every name must resolve.

### Progression beats and flight incidents

`BEATS` in `tools/progression.py` holds one authored beat per
progression stat (12); the generic fallback is a safety net, not a
substitute for a missing row. `INCIDENTS` in `tools/flight.py` holds
incident name → prose; the cumulative draw edges in `incident()` must
cover every incident and end at 100, or later rows are validated but
never drawn. `RESPONSES` rows are
(label, minutes, fuel, credits, damage).

### Pressure fixtures (`test/fixtures/pressure_cases.json`)

Fixture pack for the 1.11 director, invited by the parallel
development guide. Each case is either a minimal checkpoint `snapshot`
in the shape `actionPlan` already reads, or `forge_requests` for the
story forge, plus an `expect` block (mode, included/excluded choices,
order prefix, rejection reasons, priority kinds, private strings that
must not appear in the public plan). Required kinds: masked-contact,
shared-site, expired-offer, unavailable-actor, tie,
no-verified-berth. Fixtures pin behaviour; they are not campaign
records and grant nothing.

### Intel cases, region lanes, journey projects (1.13/1.14)

Shipped tables, checked by the validator and pinned by
`test/fixtures/shipped_tables.json` (update table and fixture
together). Intel case rows carry `entry`, `hook`, `record`,
`subject`, `title`, `trace`, `witness`, `zone`; `zone` is `any` or
a `PLACES` key in `tools/intel.py` (26 zones: the Batch 2
location cases plus A-021's twelve public-location zones;
hidden/member-only sites are never intel zones), and officers
are Aegis Accord seed IDs except the three recorded
`assigned hunter` stages (the hunter is assigned per case).
Region lane goods must resolve in a gear table; stages run
warning → shortage → critical → restored. Journey keyword tracks
match role text by lowercase substring, keywords are unique across
tracks, and the empty-keyword fallback stays last. Batch 1 guards
the joins; Batch 2 filled the tables (intel 21, lanes 6) and
A-021 widened intel to 33 cases / 26 zones, leaving Lehon
(LOC012), the Unknown Regions (LOC024), the Sooted Till
(LOC031) and the four hidden sites drawing only `any` cases.

## ID rules

- Locations: `LOC001`–`LOC034` today; new locations take the next free
  number. Review each additional world with its civic, trade, Gate and narrator records.
- NPCs: faction-prefixed codes with a number (`JEDI001`, `CIV003`),
  plus the deliberately ambiguous `ARC-*` identities. The prefix is
  the faction code where one exists.
- Gear sheet IDs: `WPN-` weapons (1000s lightsabers, 2000s melee,
  3000s ranged), `ARM-` armor, `CLO-` accessories, with sibling
  families for consumables, materials, mods and artifacts on the
  sheets. The registry carries the sheet ID for traceability; the
  engine keys items by name.
- Factions: four-letter catalog codes (`JEDI`, `MAND`, …) plus `NONE`
  for the unaffiliated.
- Story cases: lowercase single-word keys, shared by the bank,
  `storyLocks['case']`, `environment()` and `storyRoster`.

## Sibling rows

| Adding… | Also add / check |
| --- | --- |
| A location | seed location + site + civic polity + commerce row + narrator card, or the validator fails; site-less locations are a deliberate, recorded exception |
| A faction | catalog entry + doctrine + names + kit + signature catalog + narrator card |
| A story case | bank row + `storyLocks['case']` + `environment()` pattern + `storyRoster` entry if roster-linked |
| A pool value | its text-map row (motives/voices/costs) or stage-clock row (pace) in the same change |
| A flight incident | one more cumulative draw edge, still ending at 100 |
| A kit or stock item | a resolving gear row (registry, signature catalog or engine GEAR) |
| A gear item | regenerate registry and loot pools together from the sheets |
| An enemy family | family body mapping + a site foe slot (game-owned; see stubs) |

## Validator usage

```sh
python3 -B tools/cross_reference.py            # report; exit 1 on errors
python3 -B tools/cross_reference.py <root>     # check another tree
python3 -m unittest discover -s tools -p 'test_*.py'
flutter test
```

The validator parses data files as text; it never imports game code.
Checks are presence-aware: a table absent on a branch is reported as
skipped, while a half-present pair is an error. Deliberate exceptions
live in `WAIVERS` with reasons; the test suite fails if a waiver stops
being used, so waivers only shrink. Adding a table means adding its
checks in the same PR. `tools/drift_check.py` separately guards
version agreement, the pinned core copy and the Dispatch fingerprint:
changing a Dispatch closure source requires rebuilding Dispatch and
refreshing the fingerprint before merge.

## Fixture versus shipped

Shipped data is read by the game at runtime and must satisfy every
join above. Fixture data exists to pin behaviour for a system still
being built: it lives under `test/fixtures/`, uses only shapes the
receiving code already reads (or the shape the PR description proposes
for review), and is promoted into a shipped table only when the owning
interface lands. Never wire provisional data into a save, a pool or a
generator to "test it live".

## Game-owned systems (stubs)

The following are owned by the game side. This page deliberately does
not define their contracts; read the owning code and docs, and confirm
the interface in the PR before authoring dependent data.

- Action director / pressure ranking / resolution (`lib/core/action_director.dart`, [action director](action-director.md))
- Scene brief projection (`lib/core/scene_brief.dart`, [scene brief](scene-brief.md))
- Campaign save format, ledgers and migrations ([campaign persistence](campaign-persistence.md), [rebuild](rebuild.md))
- Flight settlement, ship and crew rules (`tools/flight.py` beyond the incident table, [flight](flight.md))
- Social memory, relays and contact book ([social](social.md), [contacts](contacts.md))
- Gate generation and inhabitants (`lib/core/gate.dart`, `lib/core/inhabitants.dart`)
- NPC compiler and catalog classes (`lib/core/npc_compiler.dart`, `lib/core/npc_catalog.dart`)
- Faction standing, contracts and economy (`tools/factions.py`, [factions](factions.md))
- Portraits and appearance ([living identity](living-identity.md))
- Release packaging, Dispatch build and the pinned core ([merge policy](merge-policy.md), `UPDATE-GAME.md`)

## Authoring checklist

- [ ] Work ID and base commit recorded; open PRs checked for overlap.
- [ ] Rows added to the owning table only; sibling rows included.
- [ ] IDs stable and unique; cross-references by ID or exact name.
- [ ] Pool growth appended, lockstep maps updated, draw shift noted.
- [ ] Provisional data in fixtures, not wired into shipped tables.
- [ ] `tools/cross_reference.py` clean, waivers unchanged or shrunk.
- [ ] Python and Flutter suites run; results recorded in the PR.

## Witness accounts
[Account inputs](impressions.md) use a stable social ID per original witness and a shared case ID. Never assign a second witness ID to an echo. Derived reactions belong only to the engine.

## Trait framework · 1.20.2

[Trait bank v1](../skills/traits-121.md) · Edit the source cards and regenerate the provisional table with the pinned compiler.

Public response minutes are original costs. Match incident IDs to the trait bank and check [D-015](pursuits.md) before adding a new row.
