# Gear and Gate loot · 1.8.1

[PR #1](https://github.com/NathanW22/New-SGR-ChatGPT-/pull/1) supplied two generated JSON tables at [the reviewed revision](https://github.com/NathanW22/New-SGR-ChatGPT-/commit/e2658c77c1d99b3949d18d9d78795706e571c46b). The original sheet compiler and source workbook were absent. Preserve these imports verbatim until a reviewed data refresh supplies replacements. Record the real generator and input versions if available during that refresh.

- [Equipment](../assets/gear_registry.json) contains 342 entries from 345 source rows. The metadata records three duplicate names. Per-save gear and existing engine equipment take priority. A sniper rifle enables a ranged attack and adds aim. It provides no extra blaster damage. Off-hand items must be stowed before equipping a two-handed weapon.
- [Pools](../assets/gate_loot_pools.json) cover seven ranks and five roles. Generated sentient equipment uses a deterministic weighted draw. Existing lightsabers, hazard kits and non-sentient drops keep their established treatment. Named items remain reserved for deliberate placement.
- Flutter loads the bundled files at startup. The Dart generator reads the release files relative to its script. A missing table leaves the original encounter fallback in place. Standalone browser Dispatch retains legacy signature equipment for replay continuity.

Run the Python and Flutter suites and verify the [source catalog](SKILLS.md) when changing the tables. Preserve existing Gate inventory and depleted items during updates. A registry entry never grants an item to the player.
