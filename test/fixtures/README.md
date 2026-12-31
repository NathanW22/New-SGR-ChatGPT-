# Sheet conversion fixtures

> Stamp: last reviewed against main 1.20.0+38 (3614f47), 2026-12-30.

Provisional data in test fixtures until the receiving code exists
(`docs/parallel-development.md`). Nothing in the engine reads these
files, they are not bundled in `pubspec.yaml`, and a draft regeneration
never changes a live inventory, registry or loot pool. The sheets stay
canonical; `tools/gear_import.py` regenerates every file here from the
pinned input revision, and `tools/cross_reference.py` checks fixture
shape, references and provenance.

| File | Rows | What |
|---|---|---|
| `sheet_export.json` | 9 sheets | Verbatim pinned export of the canonical sheets (clean10 gear fill, 2026-12-30; Abilities schema v2 95, Sith Artifacts 5-sample pin pending parallel batch) |
| `sheet_export.stamp.json` | — | Input revision, sha256 and per-sheet counts of the pinned clean8 export (SGR_Abilities 5 there is the pinned input, not the canonical sheet: the approved roster is 95, see `force_abilities.v1.json` below; the pin moves only with a new input revision) |
| `consumables.json` | 67 | Consumables with effect tokens and durations normalized; sheet strings preserved verbatim. No use/consume op exists yet, and none is implied by the tokens |
| `crafting.json` | 469 | Recipes with `MAT-id:qty` materials parsed; 334 gear-subset recipes flagged `gear_subset` (the rest are 67 consumable and 68 mod recipes carried for completeness). Every recipe starts at BaseTier E; result tier is the lowest material tier consumed |
| `materials_loc_join.json` | 33 + 27 | Materials joined to LOC IDs only where `FoundAt` names that place; generic source kinds (trade, salvage, …) and places with no LOC ID (jedha, thyferra, verpine) are listed explicitly, never invented. Site materials are the 27 gate-site strings, with lexical candidate sheet IDs where one matches |
| `aegis_accord.json` | 4 classes, 7 gangs, 14 inmates | Aegis Accord crime classification, warrant lifecycle, Kaelor prison structure, gang ecosystem and corruption hooks, shaped for 1.12 SOCIAL / 1.13 INTEL. The referral → warrant → custody interface shipped in 1.13; the fixture remains the design record for gangs, classification and corruption hooks |
| `engine_inputs.json` | 35 foe, 24 contract, 32 choice, 15 inventory rows | Batch B engine-inputs contract (docs/engine-inputs.md): anchoring tables (foe/contract/crew/difficulty/minutes), structured choice pools, reason-coded op bands, brief v2 golden with character-derived totals, delta proposal + receipt format, and the 15-domain formula inventory with derived tables (travel/XP/market/loot/crafting/ship/gate/bounty) for Nathan's engine-computes rule. No engine code reads it yet |
| `narrator_flags.json` | 7 examples, 9 emission cases | Narrator flag contract: optional `flags[]` emission, dedupe/cap/rotation, privacy-stripped export. No engine code reads flags yet; `tools/narrator_flags.py` validates and provides local append/export tooling |
| `state_engine.json` | 33 events, 72 barks, 34 dressing | Batch C1 state-engine contract (docs/state-engine.md): disposition deltas/bands, mission stage machine, warrant bounty + debt + classification formulas, conditions ledger, folder-card selection, dressing/bark/price/minor-actor tables, prose-lint lexicon+corpus, social vocab, host manifest. Engine owns every formula; AI receives results. Consequences shipped in 1.13 (`tools/consequences.py`, direct-subject row pinned to this fixture); barks, dressing and minor-actor tables remain unwired |
| `polish_pack.json` | 23 palettes, 30 fills, 34 duties | Batch C2 polish pack (docs/polish-pack.md): life pools, gate palettes, contact circles, crate themes, compiler pools/schedules, QoL display, armor-ceiling measurement, flight responses, forge approach, catalog additions, registry fills, story vocab, vocab drift, routes duties, examples. Pool widenings shift seeded draws; land with a version bump. No engine code reads it yet |
| `context_diet.json` | 3 golden locations, 16 salvage cases | Batch A context-diet contract (docs/context-diet.md): local-full NPC selection goldens recomputed from seed, generation delta envelope, history ledger format, lenient-parse corpus, unified policy texts (incl. Nathan's engine-computes-every-derivative rule), derived-results brief contract and measured token anatomy. Batch A sandbox half wired in 1.13 (local-full selection, hidden sites excluded); folder-path policy, parser salvage and `flags[]` emission remain staged for 1.17 PARITY |
| `pressure_cases.json` | 8 | Pressure/director cases for 1.11: masked-contact, shared-site, expired-offer, unavailable-actor, tie and no-verified-berth snapshots with include/exclude expectations. Validator-checked; see `docs/data-authoring.md` |
| `narrator_contract.json` | 20 salvage cases, 8 seams | Single narrator contract (docs/narrator-contract.md): response keys, flags[] accepted (max 2/turn, malformed drops individually), echoes dropped, salvage parse, policy composition, forbidden computed-value asks, exact ChatGPT wiring seams. Wiring staged for 1.17 PARITY |
| `parity_matrix.json` | 4 surfaces, 14 features | 1.17 PARITY host matrix (docs/parity-matrix.md): folder host / Flutter Play folder / sandbox / Dispatch, incl. intel_cases.json pubspec gap and Dispatch closure gaps, measured from pubspec + fingerprint |
| `error_catalogue.json` | 665 messages | Error-message catalogue (docs/error-messages.md): every require/throw literal with sites, category and actionable rewrite; validator fails on an uncatalogued message |
| `shipped_tables.json` | 33 intel, 6 lanes, 6 projects | Golden snapshot of the shipped 1.13/1.14 tables (intel cases/officers, region lanes/stages/methods, journey projects). Owning tables stay canonical; the validator recomputes this shape from them, so a content fill updates table and fixture together |
| `career_exercises.json` | 12 | D-006 career.exercises.v1 pre-fill: one alternate practice exercise (preparation, constrained rehearsal, verification) per named aim in `tools/ambitions.py` PATHS, 36 proposed steps beside the 36 live steps; GENERAL/INCOME untouched, no XP/rank/money or goal completion. Selection wiring and the legacy default are ChatGPT's (docs/width-targets.md) |
| `transfer_parity.json` | 10 | D-008 transfer.parity.v1 pre-fill: synthetic round trips crossing Intel/Galaxy/Missions/Ship/History with portable-to-linked and linked-to-portable, resume/interrupted/retry covered per direction, exact preserve tags and denied private markers. Transfer adapters are ChatGPT's; no new runtime verbs |
| `relic_traits.json` | 27 | Trait/protection flavour per gate site. Alignment label and corruption fields are excluded pending Nathan's provenance call — corruption is assigned by provenance, never as a template stat. The 5 sheet artifact samples are traceability only, not merged into site rows |
| `portrait_observations.json` | 20 | D-007 portrait.observation.v1 matrix (docs/width-targets.md): Equipped/Injury/Cybernetic/Condition/Disguise × observed/unseen/unchanged/cleared, synthetic only. Expected display is the last observed state; each row carries a forbidden private marker in the concealed input. Validator replicates `tools/portrait_view.py` details(); Dart/offline projection checks are ChatGPT's once wired |
| `artifact_provenance.v1.json` | 75 | A-023 artifact.provenance.v1 roster (Sith Artifacts schema v2), superseded by v2 below; retained as the schema-v2 record |
| `artifact_provenance.v2.json` | 75 | A-026 artifact.provenance.v2 roster (Sith Artifacts schema v3, Nathan directive 2026-12-30): E10/D14/C19/B16/A9/S7 across 11 provenance types, origin/custody/intent on every row, 1-2 buffs per artifact (75/75 exactly two, 150 tokens), corruption as none (43) or drift_if_<condition> (32) with tier-derived corruption_rate, aff_CRP forbidden, Aegis custody classes, S loot_only. No artifact verb reads it yet; the sheet is canonical |
| `artifact_corruption.v1.json` | 75 profiles, 6 stages, 120 reaction cells, 24 goldens | A-026 artifact.corruption.v1: provenance-gated 0-100 corruption track (32 conditional / 43 benign), trigger+sustained gains by tier/intent, resistance and decay/removal paths, portrait stages across eyes/skin/posture/shadow, NPC reaction matrix resolving 24 factions x 5 stages x 4 relationships x 3 sensitivity bands = 1,440 combinations, and the 100% Sith-whisper/physical-cold/sadness/hopelessness aura with Aegis Accord escalation. Wiring is ChatGPT LENGTH |
| `force_abilities.v1.json` | 95 | A-015 force.abilities.v1 roster pre-fill: E8/D17/C29/B24/A10/S7, Universal 55 / Dark 19 / Light 21, 5 ichor/Nightsister variants, 92 learnable + 3 not-learnable plot devices; engine-token effects, cost ladder E2/D4/C6/B8/A12/S16, drift/witness tags instead of template corruption. No ability verb reads it yet; the Abilities sheet is unreachable (IDs 404), so the schema v2 roster CSV in A-015 is the import record |
| `force_vocabulary.json` | 4 renames, 11 alias cases | A-008 force.vocabulary.v1: drafted Force/ichor replacements (Sorcerer/Sith Sorcerer/Dathomiri Magick/magick-twisted sentries) with preserved IDs, exact alias-resolution cases and pinned shipped magick/sorcerer counts (10 + 12). Live rename + Dispatch rebuild + saved-string alias wiring are ChatGPT's (LENGTH); validator fails on a new occurrence or a stale record |
| `reunion_knowledge.json` | 12 | D-010 reunion.knowledge.v1 matrix (docs/width-targets.md): original/duplicate/testimony × ahead/elapsed × present/uninformed, RK001–RK012 witness varying fastest, synthetic subjects only. Knowledge is witnessed exactly when the witness was present; the deadline and the record's existence grant nothing, and this first matrix has no report deliveries. Custody/travel/time routing against these goldens is ChatGPT's; no runtime code reads it |

Mods, enhancements and enhancement currency are explicitly excluded
from conversion: they need per-instance socket identity, which
name-keyed PC items do not have yet. Mod recipes appear in
`crafting.json` only because the crafting sheet contains them; no mod
table is converted.

For a new table version, create a new input revision, update the stamp
deliberately, regenerate, and land the result as a reviewed data
refresh — see `docs/gear-import.md` and `skills/README.md`.

## 1.20.0 coverage

| File | Count | Purpose |
| --- | --- | --- |
| `public_event.templates.v1.json` | 28 | D-012 public_event.templates.v1 pre-fill: PE005–PE032 provisional causes beside live PE001–PE004 (32 distinct causes, eight issue-43 families × four), shipped freight/market/transit/alley vocabulary only, positive integer campaign minutes, existing gear/consumable name or null. Live catalogue untouched; promotion and routes are ChatGPT's (A-019) |
| `public_event.entry.v1.json` | 24 | D-012 public_event.entry.v1 matrix: before/during/aftermath/never × direct/indirect/obstructed × continuous/restored. Only a direct view reveals a phase cue; obstructed and never present reveal nothing; resume pins the same incident and phase with no reroll |
| `public_event.ambush.v1.json` | 18 | D-012 public_event.ambush.v1 matrix: bystander/opportunistic/deliberate × undetected/suspected/recognized × engaged/disengaged. Deliberate pursuit requires verified identity and route knowledge; undetected reveals no hostile cue; disengaged never forces combat |
| `public_event.settlement.v1.json` | 16 | D-012 public_event.settlement.v1 matrix: intervene/observe/pass/return × witnessed/unseen × original/retry. Exactly one settlement per event; retry returns the same receipt with no duplicate payout; reputation only for witnessed contribution |

D-011 has 24 live cases and 24 independent fixtures. See docs/impressions.md. Gate site proposals remain in gate_sites_121.patch until replay and access are versioned.
