# Gear and Gate loot · 1.8.1, provenance refresh 1.12.0

[PR #1](https://github.com/NathanW22/New-SGR-ChatGPT-/pull/1) supplied two generated JSON tables at [the reviewed revision](https://github.com/NathanW22/New-SGR-ChatGPT-/commit/e2658c77c1d99b3949d18d9d78795706e571c46b). The original sheet compiler and source workbook were absent. The 2026-12-30 refresh supplied the compiler and a pinned JSON export of the workbook. `tools/gear_import.py` is the compiler, and `test/fixtures/sheet_export.json` (clean10 gear fill, 2026-12-30, sha256 in `test/fixtures/sheet_export.stamp.json`) is the pinned input revision; the clean8 v7 pin it replaces reproduced all 342 registry entries exactly at the 1.12.0 provenance refresh. The three dropped duplicate generics (WPN-2001 Vibroblade, WPN-3001 DH-17, WPN-3002 E-11) remain dropped pending Nathan's merge/rename call in the sheets.

- [Equipment](../assets/gear_registry.json) contains 396 entries from 399 source rows. The metadata records three duplicate names. Per-save gear and existing engine equipment take priority. A sniper rifle enables a ranged attack and adds aim. It provides no extra blaster damage. Off-hand items must be stowed before equipping a two-handed weapon.
- [Pools](../assets/gate_loot_pools.json) cover seven ranks and five roles. Generated sentient equipment uses a deterministic weighted draw. Existing lightsabers, hazard kits and non-sentient drops keep their established treatment. Named items remain reserved for deliberate placement.
- Flutter loads the bundled files at startup. The Dart generator reads the release files relative to its script. A missing table leaves the original encounter fallback in place. Standalone browser Dispatch retains legacy signature equipment for replay continuity.

Run the Python and Flutter suites and verify the [source catalog](SKILLS.md) when changing the tables. Preserve existing Gate inventory and depleted items during updates. A registry entry never grants an item to the player.

## Pool reachability and named tiers (2026-12-30 audit)

Every unnamed registry item must appear in at least one loot pool. CLO-6033 Echani Duelist Silks (B, rare) was the one exception: it is the only duel-effect accessory, and no pool role admitted duel accessories, so it was unreachable. The compiler's Elite role now admits duel-effect accessories alongside Blade/Vibro weapons (Guardian stays Force/blade); regeneration added exactly four entries — Echani Duelist Silks in the B/A/S/EX Elite pools (weights 30/15/6/6) — for 1,230 pool entries, with the registry byte-identical and the pinned sheet input untouched. No sheet sync is needed for this fix; it is a compiler eligibility rule, not a sheet value. The validator (`tools/cross_reference.py`) now fails on any unnamed item in no pool without a reviewed `POOL_EXCLUSION_REVIEW` record (empty today), and on stale exclusion records.

Registry `named` means the sheet row carries the `legendary` tag; Nathan's S-rank rule applies to named canon-owner items. Of 57 named rows, 53 are S and 4 are A legendary generics with no canon owner (WPN-2041 Amphistaff, ARM-5065 Droideka Shield Generator (Salvaged), ARM-5024/ARM-5014 Mandalorian beskar plate/helmet); they stay A (bonus 12 with the named bump, under named-canon S at 15) and hand-placed. The 11 unnamed S rows are all rare heavy/sniper military weapon models with no owner, pooled as endgame generics. All 15 are recorded per item in the validator's `NAMED_TIER_REVIEW`; a new named row below S, a new unnamed S row, or a stale record (renamed/re-tiered/re-tagged item) fails validation until reviewed or fixed in the sheets. If Nathan or ChatGPT instead want any of the four A legendary generics re-tiered to S or pooled, that is a sheet edit first (Tier/Tags on the rows above), then a new pinned input revision and regeneration — do not edit the registry or pools directly.

## Regenerate

```sh
python3 -B tools/gear_import.py           # registry, pools, fixtures
python3 -B tools/gear_import.py --check   # fail if outputs drift
python3 -B tools/gear_browser_export.py           # gear browser dataset + loot pools
python3 -B tools/gear_browser_export.py --check   # fail if it drifts
python3 -B tools/gear_browser_export.py --options # sheets, tiers, pools
python3 -B tools/gear_browser_export.py --roll SEED [--tier T] [--pool all|SHEET]
```

The Gear Browser generator (`tools/gear_browser_export.py`, A-024) sits beside the NPC/Gate generator (`tools/generate.dart`) and this compiler: from the same pinned export it regenerates `test/fixtures/gear_browser.v1.json` (gear.browser.v1), the verbatim row dataset for every sheet in the pin (crafting included) plus deterministic loot-roll pools. Its loot policy matches the gate loot pools — named/legendary items excluded from every pool (hand-placed), crafting browsable and never loot — and its roll is seeded (seed in, result out), read-only against any save, and grants nothing. Counts, revision and sha256 are read from the stamp, so a re-pin plus regeneration needs no tool edit. See the [AI generator guide](SGR-AI-Generator-Guide.md) and `examples/gear_browser.json`.

The sheets stay canonical. For a new table version, create a new input
revision, update the stamp deliberately, regenerate, and land the
result as a reviewed data refresh; a draft run never changes a live
inventory, registry or loot pool.

## Conversion fixtures

Consumables (67), crafting (467 recipes, 334 gear subset), the
materials-to-LOC join (33 materials, 27 site materials) and relic
trait flavour (27 sites) are converted as provisional fixtures under
`test/fixtures/` — see its README. No use, craft or relic system reads
them and they are not bundled assets. Mods are excluded until
per-instance item identity exists; relic label and corruption fields
are excluded pending the provenance call.

## Batch 1 gear fill (2026-12-30, A-022)

Nathan-approved sheet fill, synced as the clean10 pinned revision:
Weapons 215 → 233 (D 9 → 21, melee A 1 → 7), Armor 78 → 98
(A 3 → 15, S 0 → 8, one legendary S per faction, hand-placed and
excluded from pools and crafting), Accessories 52 → 68 (mid-tier
D/C/B 12 → 28), Consumables 51 → 67 (16 faction variants, two per
faction), Materials 21 → 33 (B 2 → 8), Mods 95 → 107 (E 0 → 12),
Crafting 399 → 469 recipes (70 new; S legendary armor and
enhancement/currency mods excluded, flagged on the board).
Registry 342 → 396 entries from 399 source rows (three dropped
duplicate generics unchanged, Nathan's call); pools 1,230 → 1,429
entries, every unnamed item pooled, named items excluded. The
`mmo` tag on WPN-3095/WPN-3096 was stripped at this approved sheet
sync (A-013). Abilities syncs at schema v2 (95 rows); Sith
Artifacts stays at the 5-sample pin in this export pending the
parallel provenance-schema batch, whose live sheet changed during
this fill — that batch owns its own pin update. Armor stack
(armor-effect best bonus per slot) recomputes 51 → 99 with A/S
armor in every slot; no cap applied, A-009 remains Nathan's
tuning call. Merge after #48 → #51 → #49 → #50; board and
validator files are shared, union rebases expected.

## Portable lookup and preview

The Gear Browser indexes 1,173 rows in nine sheets and hides locked future identities from search. Try `python3 -B SGR.py gear --search dagger --count 3` or `python3 -B SGR.py gear --roll cargo --pool weapons --tier C --count 3`. Run `python3 -B SGR.py gear` for filters. Each preview returns at most 50 rows and grants nothing. Only 537 items qualify. Named items stay hand-placed. Abilities, recipes and five historical artifact samples remain searchable for reference.

The native Linux command `tools/sgr-host-linux-x64 gear` accepts the same arguments with Python 3 installed. Searches include names, descriptions, IDs and tags. Use the same case-sensitive seed and pinned revision to replay a draw. Draws are independent and may repeat. The authoring command without arguments rebuilds the fixture. Both game entry points are read-only.

### Sourcing review

The ten A-024-S proposals stay in test fixtures. Current Gate draws still use 1,429 entries. The 1,515-entry proposal needs its own migration and replay tests. The validator checks all 75 placements against artifact_provenance.v2.json. Named mod recipes RCP-0355 and RCP-0375 are absent from the current recipe pin. Do not craft them. Duplicate target IDs, socket mismatches and missing high-tier options remain recorded for content review.
