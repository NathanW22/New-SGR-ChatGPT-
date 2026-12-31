# Polish pack — Batch C2 (engine-dependence Tier 3, #19–#34)

> Batch 3 update (2026-12-30): pool lifts landed in owning tables —
> life goals 6→24, contact circle pools 4–5→8, catalog paths 2→3 for all
> 25 factions, duties 24→58 of 211 seed NPCs, crate theme names all
> resolvable in a gear table, registry empty buffs (9) and descriptions
> (21) filled, flight incident responses tabled in `tools/flight.py`.
> Still staged/spec: gate palettes, compiler pools/schedules, contact
> origins (single-string type), flight response *selection*, QoL display
> wiring, forge approach (open call, both options in fixture). Pool
> widenings shift seeded draws: land with a version bump.

Second half of Batch C: small strengthening items, guarded by validator
coverage pack 2 (#19). **Fixture + validator + one doc-fossil fix; no
engine wiring** (ChatGPT creates the game; Muse adds
data/fixtures/specs/tooling). Contract:
`test/fixtures/polish_pack.json`, checked by the presence-aware
`polish.*` section of `tools/cross_reference.py`. Based on main
`99a83ada` (1.12.1+29). Independent of PR #17/#18 and Batch C1; all touch
`tools/cross_reference.py` + `test/fixtures/README.md`, so later merges
need a trivial rebase of those two files.

**Hard rule (Nathan, 2026-12-30):** all calculations, formulas and
derivative values are handled by the engine; the AI uses the results and
never calculates, derives or estimates a number. Polish rows that carry
numbers (armor stack, flight response costs, crate bonuses via existing
quality ladder) are engine-stamped results, not AI inputs.

**Seeded-draw caveat:** pool widenings (#20–#24, #28–#29) shift seeded
draws. Land them with a version bump as done for gate pools, never
silently. Rows are in owning-table shape so ChatGPT can lift them into
`life.dart`, `sites.dart`, `contact_web.dart`, `progression.py`,
`npc_compiler.dart`, `story_forge.dart`, `routes.dart` directly.

## What's in the fixture

- **#19 Validator pack 2** — `polish.*` checks implemented in
  `cross_reference.py`: commerce STOCK join (supplier lookup cannot
  crash on a bad row), routes duties join, contact circles, life pools,
  crate themes, gate palettes, forge approach, registry fills, story
  vocab, vocab drift, examples, flight responses, catalog additions.
  Commerce/network/world_sim/portrait internals beyond the STOCK join
  are deferred to their owning interfaces (1.14) — listed in fixture.
- **#20 Life pools** — daily goals 6 → 24 (faction/role-tagged),
  aspirations → 14; existing strings kept verbatim at the head.
- **#21 Gate palettes** — 23 thin sites (of 27) get +1 foe and +1 hazard
  (tell/counter shape) from existing family vocabulary; 6-chamber Gates
  stop repeating inside one run.
- **#22 Contact circles** — 7 circles, pools 4–5 → 8 classes, origins
  1 → 4 per circle; no existing class/origin dropped.
- **#23 Crate themes** — +4 themes (medic/slicer/duelist/smuggler) × 5
  items, slot/effect vocabulary-checked, selection keywords beside the
  existing sentinel/pilot/field rule.
- **#24 Compiler filler + schedules** — 10 thin pools widened to 6–12;
  6 schedule templates by class group replacing the identical 6-block
  day; filler derivation rules so "local language pending" / "Registry
  validation pending" never reach host context as facts.
- **#25 QoL display** — spec rows: /menu lists all 13 commands (adds
  /brief), /inventory dedupes equipped, /history stamped, unknown-menu
  error lists valid commands, display shows derived totals only.
- **#26 Armor ceiling** — measured registry stack: best armor bonus per
  slot sums to **51** (chest 12 + off 12 + head/feet/legs/utility 6 +
  back 3) against attack cap 100; scan's 61 included other sources.
  Cap options (30/40/none) recorded; decision is Nathan/ChatGPT.
  Starved slots recorded (feet 2, legs 3, back 3 vs main 212).
- **#27 Flight incidents** — 12 incidents × 2 incident-specific
  responses with engine-stamped costs/minutes, joining INCIDENTS keys.
- **#28 Story-forge approach** — 6 → 10 (negotiation, misdirection,
  endurance, sacrifice), parity with sibling pools.
- **#29 Catalog wings/paths/homes** — additions for the 10 thinnest
  factions (wings=2 / homes=1 rows); widening all 25 paths deferred to
  1.15 draw batch.
- **#30 Registry empties + story vocab** — all 9 empty buffs and 21
  empty descriptions filled (sheets stay canonical; fills await sheet
  sync); 6 non-faction story labels carry reviewed records
  (local_authority kind, one mapped to HUTT).
- **#31 Vocab drift guard** — rank sets (gate E–S vs inhabitants E–EX),
  slot aliases, three attribute systems recorded; validator errors on
  drift, no renames proposed. EMP stays sheet/hidden only.
- **#32 Routes/timeline** — duties for 34 faction leads/seconds not
  already covered (24 existing + 34 = 58 of 211 NPCs with duties (Batch 3 landed the 34 rows)),
  places joining seed locations. Hidden-house NPCs keep secrecy: duty
  place is their seed loc, never routed publicly.
- **#33 Doc fossils** — `docs/next-milestone.md` replaced with a pointer
  to ROADMAP.md (was the pre-1.5 "playable opening" plan).
  `docs/dispatch.md` "28 named roster" flagged, not edited: the roster
  now reads 211, matching the seed; the timeline-lab subset size
  still needs ChatGPT confirmation.
- **#34 Examples pack** — 8 minimal valid examples (social observe/
  promise, disposition event, mission/warrant/debt/condition records,
  reason-op buy), shape-checked by the validator.

## Token impact

Polish is mostly immersion/robustness, not token cuts: wider pools mean
the AI improvises less dressing (est. small saving, unmeasured);
validator pack 2 prevents content-join crashes that cost full retries.
Fixture is 40,429 chars on disk, 0 tok/call until wired (not bundled).

## Decisions for Nathan

1. Armor cap (30 / 40 / none) — measurement shipped, tuning is yours.
2. Registry fills landed in `assets/gear_registry.json` (Batch 3);
   sheets stay canonical, so sync the 30 values back to the sheets
   before the next gear_import regeneration overwrites them.
3. Pool widenings shift seeded draws — confirm the version-bump landing.
