# Sheet conversion fixtures

Provisional data in test fixtures until the receiving code exists
(`docs/parallel-development.md`). Nothing in the engine reads these
files, they are not bundled in `pubspec.yaml`, and a draft regeneration
never changes a live inventory, registry or loot pool. The sheets stay
canonical; `tools/gear_import.py` regenerates every file here from the
pinned input revision, and `tools/cross_reference.py` checks fixture
shape, references and provenance.

| File | Rows | What |
|---|---|---|
| `sheet_export.json` | 9 sheets | Verbatim pinned export of the canonical sheets (clean8 v7, 2026-09-30) |
| `sheet_export.stamp.json` | — | Input revision, sha256 and per-sheet counts |
| `consumables.json` | 51 | Consumables with effect tokens and durations normalized; sheet strings preserved verbatim. No use/consume op exists yet, and none is implied by the tokens |
| `crafting.json` | 399 | Recipes with `MAT-id:qty` materials parsed; 288 gear-subset recipes flagged `gear_subset` (the rest are 51 consumable and 60 mod recipes carried for completeness). Every recipe starts at BaseTier E; result tier is the lowest material tier consumed |
| `materials_loc_join.json` | 21 + 27 | Materials joined to LOC IDs only where `FoundAt` names that place; generic source kinds (trade, salvage, …) and places with no LOC ID (jedha, thyferra, verpine) are listed explicitly, never invented. Site materials are the 27 gate-site strings, with lexical candidate sheet IDs where one matches |
| `aegis_accord.json` | 4 classes, 7 gangs, 14 inmates | Aegis Accord crime classification, warrant lifecycle, Kaelor prison structure, gang ecosystem and corruption hooks, shaped for 1.12 SOCIAL / 1.13 INTEL. No crime or warrant interface exists yet |
| `relic_traits.json` | 27 | Trait/protection flavour per gate site. Alignment label and corruption fields are excluded pending Nathan's provenance call — corruption is assigned by provenance, never as a template stat. The 5 sheet artifact samples are traceability only, not merged into site rows |
| `engine_inputs.json` | 35 foe, 24 contract, 32 choice, 15 inventory rows | Batch B engine-inputs contract (docs/engine-inputs.md): anchoring tables (foe/contract/crew/difficulty/minutes), structured choice pools, reason-coded op bands, brief v2 golden with character-derived totals, delta proposal + receipt format, and the 15-domain formula inventory with derived tables (travel/XP/market/loot/crafting/ship/gate/bounty) for Nathan's engine-computes rule. No engine code reads it yet |

Mods, enhancements and enhancement currency are explicitly excluded
from conversion: they need per-instance socket identity, which
name-keyed PC items do not have yet. Mod recipes appear in
`crafting.json` only because the crafting sheet contains them; no mod
table is converted.

For a new table version, create a new input revision, update the stamp
deliberately, regenerate, and land the result as a reviewed data
refresh — see `docs/gear-import.md` and `skills/README.md`.
