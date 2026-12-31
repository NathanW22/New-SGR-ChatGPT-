# Gear and Gate loot · 1.8.1, provenance refresh 1.12.0

[PR #1](https://github.com/NathanW22/New-SGR-ChatGPT-/pull/1) supplied two generated JSON tables at [the reviewed revision](https://github.com/NathanW22/New-SGR-ChatGPT-/commit/e2658c77c1d99b3949d18d9d78795706e571c46b). The original sheet compiler and source workbook were absent. The 2026-12-30 refresh supplied the compiler and a pinned JSON export of the workbook. `tools/gear_import.py` is the compiler, and `test/fixtures/sheet_export.json` (clean8 v7, 2026-09-30, sha256 in `test/fixtures/sheet_export.stamp.json`) is the pinned input revision. Regeneration reproduced all 342 registry entries and every loot-pool entry exactly; only `meta` changed (game stamp 1.7.0 → 1.12.0, generator and input provenance added). The three dropped duplicate generics (WPN-2001 Vibroblade, WPN-3001 DH-17, WPN-3002 E-11) remain dropped pending Nathan's merge/rename call in the sheets.

- [Equipment](../assets/gear_registry.json) contains 342 entries from 345 source rows. The metadata records three duplicate names. Per-save gear and existing engine equipment take priority. A sniper rifle enables a ranged attack and adds aim. It provides no extra blaster damage. Off-hand items must be stowed before equipping a two-handed weapon.
- [Pools](../assets/gate_loot_pools.json) cover seven ranks and five roles. Generated sentient equipment uses a deterministic weighted draw. Existing lightsabers, hazard kits and non-sentient drops keep their established treatment. Named items remain reserved for deliberate placement.
- Flutter loads the bundled files at startup. The Dart generator reads the release files relative to its script. A missing table leaves the original encounter fallback in place. Standalone browser Dispatch retains legacy signature equipment for replay continuity.

Run the Python and Flutter suites and verify the [source catalog](SKILLS.md) when changing the tables. Preserve existing Gate inventory and depleted items during updates. A registry entry never grants an item to the player.

## Pool reachability and named tiers (2026-12-30 audit)

Every unnamed registry item must appear in at least one loot pool. CLO-6033 Echani Duelist Silks (B, rare) was the one exception: it is the only duel-effect accessory, and no pool role admitted duel accessories, so it was unreachable. The compiler's Elite role now admits duel-effect accessories alongside Blade/Vibro weapons (Guardian stays Force/blade); regeneration added exactly four entries — Echani Duelist Silks in the B/A/S/EX Elite pools (weights 30/15/6/6) — for 1,230 pool entries, with the registry byte-identical and the pinned sheet input untouched. No sheet sync is needed for this fix; it is a compiler eligibility rule, not a sheet value. The validator (`tools/cross_reference.py`) now fails on any unnamed item in no pool without a reviewed `POOL_EXCLUSION_REVIEW` record (empty today), and on stale exclusion records.

Registry `named` means the sheet row carries the `legendary` tag; Nathan's S-rank rule applies to named canon-owner items. Of 57 named rows, 52 are S and 5 are A legendary generics with no canon owner (WPN-2041 Amphistaff, ARM-5065 Droideka Shield Generator (Salvaged), ARM-5024/ARM-5014 Mandalorian beskar plate/helmet, CLO-6034 Naboo Royal Gown); they stay A (bonus 12 with the named bump, under named-canon S at 15) and hand-placed. The 11 unnamed S rows are all rare heavy/sniper military weapon models with no owner, pooled as endgame generics. All 16 are recorded per item in the validator's `NAMED_TIER_REVIEW`; a new named row below S, a new unnamed S row, or a stale record (renamed/re-tiered/re-tagged item) fails validation until reviewed or fixed in the sheets. If Nathan or ChatGPT instead want any of the five A legendary generics re-tiered to S or pooled, that is a sheet edit first (Tier/Tags on the rows above), then a new pinned input revision and regeneration — do not edit the registry or pools directly.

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

Consumables (51), crafting (399 recipes, 288 gear subset), the
materials-to-LOC join (21 materials, 27 site materials) and relic
trait flavour (27 sites) are converted as provisional fixtures under
`test/fixtures/` — see its README. No use, craft or relic system reads
them and they are not bundled assets. Mods are excluded until
per-instance item identity exists; relic label and corruption fields
are excluded pending the provenance call.
