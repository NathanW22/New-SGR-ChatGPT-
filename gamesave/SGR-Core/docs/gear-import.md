# Gear and Gate loot · 1.8.1, provenance refresh 1.12.0

[PR #1](https://github.com/NathanW22/New-SGR-ChatGPT-/pull/1) supplied two generated JSON tables at [the reviewed revision](https://github.com/NathanW22/New-SGR-ChatGPT-/commit/e2658c77c1d99b3949d18d9d78795706e571c46b). The original sheet compiler and source workbook were absent. The 2026-12-30 refresh supplied the compiler and a pinned JSON export of the workbook. `tools/gear_import.py` is the compiler, and `test/fixtures/sheet_export.json` (clean8 v7, 2026-09-30, sha256 in `test/fixtures/sheet_export.stamp.json`) is the pinned input revision. Regeneration reproduced all 342 registry entries and every loot-pool entry exactly; only `meta` changed (game stamp 1.7.0 → 1.12.0, generator and input provenance added). The three dropped duplicate generics (WPN-2001 Vibroblade, WPN-3001 DH-17, WPN-3002 E-11) remain dropped pending Nathan's merge/rename call in the sheets.

- [Equipment](../assets/gear_registry.json) contains 342 entries from 345 source rows. The metadata records three duplicate names. Per-save gear and existing engine equipment take priority. A sniper rifle enables a ranged attack and adds aim. It provides no extra blaster damage. Off-hand items must be stowed before equipping a two-handed weapon.
- [Pools](../assets/gate_loot_pools.json) cover seven ranks and five roles. Generated sentient equipment uses a deterministic weighted draw. Existing lightsabers, hazard kits and non-sentient drops keep their established treatment. Named items remain reserved for deliberate placement.
- Flutter loads the bundled files at startup. The Dart generator reads the release files relative to its script. A missing table leaves the original encounter fallback in place. Standalone browser Dispatch retains legacy signature equipment for replay continuity.

Run the Python and Flutter suites and verify the [source catalog](SKILLS.md) when changing the tables. Preserve existing Gate inventory and depleted items during updates. A registry entry never grants an item to the player.

## Regenerate

```sh
python3 -B tools/gear_import.py           # registry, pools, fixtures
python3 -B tools/gear_import.py --check   # fail if outputs drift
```

The sheets stay canonical. For a new table version, create a new input
revision, update the stamp deliberately, regenerate, and land the
result as a reviewed data refresh; a draft run never changes a live
inventory, registry or loot pool.

## Conversion fixtures

Consumables (51), crafting (399 recipes, 288 gear subset), the
materials-to-LOC join (21 materials, 26 site materials) and relic
trait flavour (26 sites) are converted as provisional fixtures under
`test/fixtures/` — see its README. No use, craft or relic system reads
them and they are not bundled assets. Mods are excluded until
per-instance item identity exists; relic label and corruption fields
are excluded pending the provenance call.
