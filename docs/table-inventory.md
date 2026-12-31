# Table inventory — canonical homes and sync direction

Nathan directive 2026-12-30: "Make sure tables exist for traits, abilities. Etc. Fully enhance" (A-038).

## Integration boundary

These counts are the contributor's inventory. This build validates the manifest and local paths. Remote spreadsheets have not been re-read. The reviewed export is an input to tools/gear_import.py. Abilities, recipes and five artifact examples remain reference only. Reconcile 79 proposed artifacts against 75 provenance rows and five pinned samples by ID before placement. Trait regeneration joins the 72 active references and keeps eight proposed identities separate.

## Contributor report

- Existing canonical sheets verified live: 9 (Weapons 261, Armor 110, Accessories 124, Consumables 77, Materials 33, Abilities 95, Sith Artifacts 79, Mods 109, Crafting 467). Abilities already had a table.
- New canonical sheets created sheet-first: 25 spreadsheets, 1,742 rows, one flat tab each, ID first / Name second, CSV export per sheet in SGR_CSVs, exact live read-back per sheet.
- Total: 34 sheets. Machine-readable index: `test/fixtures/table_manifest.v1.json` (90 domains: sheet / fixture / fixture_contract / golden / code / derived), checked by `table_manifest_errors()`.
- Sync direction: sheet is authoring-canonical for content rows; CSV export feeds pinned fixture/asset/code regeneration. For world/code domains (NPCs, locations, factions, story, intel, gate sites) the runtime asset/code remains canonical until ChatGPT lands the generator flip; the sheet must not be hand-diverged before then.
- Gear Browser: non-gear tables are reference data, never loot-pool entries. Browser/registry/pool regeneration only on a deliberate re-pin.

## New sheets

| Sheet | Tab | Rows | Cols | Source |
|---|---|---:|---:|---|
| `SGR_Traits` | Traits | 80 | 25 | test__fixtures__trait_bank.v1.json:traits[72]; test__fixtures__trait_depth.v1.json:card_depth[72] joined on trait_ref; test__fixtures__trait_depth.v1.json:identity_traits[8] |
| `SGR_Backgrounds` | Backgrounds | 12 | 9 | test__fixtures__trait_bank.v1.json:backgrounds[12]; test__fixtures__trait_depth.v1.json:background_depth[12] |
| `SGR_Efficiency_Rules` | Efficiency Rules | 48 | 8 | test__fixtures__trait_bank.v1.json:efficiencies[48] |
| `SGR_Attunements` | Attunements | 12 | 10 | test__fixtures__trait_depth.v1.json:attunements[12] |
| `SGR_Careers` | Careers | 26 | 16 | careers_force paths[4]; careers_martial rows[7]; careers_civilian rows[10]; careers_social rows[4]; bounty_hunting path[1] |
| `SGR_Career_Jobs` | Career Jobs | 300 | 15 | nested jobs[] in careers_force/martial/civilian/social (12 per career x 25) |
| `SGR_Ambition_Steps` | Ambition Steps | 156 | 9 | ambition_steps nested in 25 careers x6 + bounty_hunting ambition_steps[6] |
| `SGR_Bounty_Contracts` | Bounty Contracts | 36 | 17 | test__fixtures__bounty_hunting.v1.json:contracts[36] |
| `SGR_Career_Combos` | Career Combos | 233 | 12 | test__fixtures__careers_combos.v1.json:rows[153]; test__fixtures__careers_social.v1.json:combo_extension |
| `SGR_Career_Exercises` | Career Exercises | 12 | 4 | assets__career_exercises.json:rows[12] (live asset; identical copy in test__fixtures__career_exercises.json) |
| `SGR_NPCs` | NPCs | 211 | 8 | sources/assets__seed.json $.npcs |
| `SGR_Locations` | Locations | 34 | 4 | sources/assets__seed.json $.locations |
| `SGR_Factions` | Factions | 24 | 14 | code/lib_core_factions.dart factions map (Doctrine) + Aim enum; names cross-checked vs code/tools_faction_names.json |
| `SGR_Story_Cases` | Story Cases | 36 | 16 | code/lib_core_story_bank.dart cases map |
| `SGR_Intel_Cases` | Intel Cases | 33 | 9 | sources/assets__intel_cases.json $.cases |
| `SGR_Gate_Sites` | Gate Sites | 27 | 11 | code/lib_core_sites.dart sites map (loc(n) -> Site) |
| `SGR_Enemy_Families` | Enemy Families | 59 | 7 | sources/test__fixtures__enemy_family_drops.v1.json $.families |
| `SGR_Starting_Kits` | Starting Kits | 48 | 10 | sources/test__fixtures__starting_kits.v1.json $.kits |
| `SGR_Vendor_Stock` | Vendor Stock | 34 | 12 | sources/test__fixtures__vendor_stock.v1.json $.rows |
| `SGR_Vendor_Profiles` | Vendor Profiles | 10 | 12 | sources/test__fixtures__vendor_stock.v1.json $.profiles |
| `SGR_Heat_Offenses` | Heat Offenses | 24 | 6 | sources/test__fixtures__accord_heat.v1.json $.offenses |
| `SGR_Canon_Items` | Canon Items | 131 | 39 | sources/test__fixtures__canon_ownership.v1.json $.items + sources/test__fixtures__old_republic_gate_loot.v1.json $.items |
| `SGR_Owner_Sets` | Owner Sets | 52 | 9 | canon_ownership $.owner_sets (29) + old_republic_gate_loot $.owners grouped over $.items (23) |
| `SGR_Faction_Role_Loadouts` | Faction Role Loadouts | 96 | 9 | sources/test__fixtures__faction_role_loadouts.v1.json $.loadouts |
| `SGR_Aegis_Issue_Kits` | Aegis Issue Kits | 8 | 7 | sources/test__fixtures__aegis_issue_contraband.v1.json $.issue_kits |

## Judgment calls

- Career combos = 233 unique pairs, not 239: 231 in-universe pairs over 22 paths plus 2 authored signature pairs referencing paths outside the canonical 18; 239 double-counts the 8 signature pairs. Mandalorian warrior / Aegis agent / state officer have no combo rows in source; duelist remains blocked_missing_path. Full 26-career coverage would be 325 pairs and was not invented.
- Gate sites = 27 rows from `lib/core/sites.dart` on main, not 30: LOC023/026/027/028/031/032/033 have no Site entry there. A-020 additions remain held for versioned access/replay.
- Canon items = 131 by union (101 canon ownership + 44 Old Republic - 14 overlap); overlap rows keep both fixtures' allowed/forbidden paths and enhancements in separate columns.
- Owner sets = 52 (29 canon + 23 Old Republic grouped); Old Republic set bonus/attunement track are blank in source and were not invented.
- Generated deterministic IDs only where source had none: ENF-### enemy families, AEGIS-ISSUE-<ROLE>, SET-OR-<OWNER>, COMBO-NNNN, AMB-<career>-NN. Do not renumber after publish.
- Artifact fixtures cover 75 rows while the artifact sheet has 79; the 4 extra rows need provenance/corruption/placement coverage at next integration.

## Fixture-only / derived / code (never sheet)

Engine contracts (context diet, engine inputs, narrator contract/flags, state engine, polish pack, parity), golden matrices (trait evidence, pursuit, pressure, portrait, reunion, impression, transfer, public-event entry/ambush/settlement), derived tables (gear registry, live/id-keyed loot pools, gear browser, sheet pin, conversion fixtures, sourcing/mod-acquisition joins, error catalogue, shipped snapshot), provisional models (trait depth families, artifact corruption, heat matrices, quest reward bands, relic traits, force vocabulary, public-event templates), and code pools (NPC catalog, story forge, gate variety, faction signature catalog, ambitions, regions, journeys, narrator cards) stay in fixture/code/derived homes. The manifest names each domain, canonical home, and sync direction; duplicate canonical homes fail validation.
