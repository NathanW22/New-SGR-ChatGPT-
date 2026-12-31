# Artifacts: provenance schema v3 (A-023, A-026)

> Stamp: last reviewed against main 1.20.0+38, 2026-12-30.

Nathan approved the Sith Artifacts layout and full fill on
2026-12-30. The canonical sheet `SGR_Sith_Artifacts` now holds
**75 rows** (E10/D14/C19/B16/A9/S7) in schema v3, mirrored by
`test/fixtures/artifact_provenance.v2.json`
(`artifact.provenance.v2`) and checked by
`artifact_provenance_errors()` in `tools/cross_reference.py`.
Schema v3 (A-026, Nathan directive 2026-12-30) renames `effect`
to `buffs` — 1–2 engine tokens per artifact, 75/75 rows carrying
exactly two — and adds `corruption_rate`, which is `none` on
benign rows and a tier-derived rate class only where the
conditional rule can fire. The 0–100 corruption track, portrait
stages, NPC reaction matrix and 100% aura live in
[artifact-corruption.md](artifact-corruption.md) and
`test/fixtures/artifact_corruption.v1.json`.
The sheet carries a `Schema` tab with the same conventions.
No engine verb reads artifacts yet; wiring is LENGTH (ChatGPT).

## The provenance rule (A-007)

Corruption requires **source, custody and intent** before any
corruption effect exists. The schema encodes that as data:

- `origin_source` — where the artifact came from (lowercase token).
- `custody_chain` — holder tokens joined by `>`, at least three
  distinct holders, ending `current_*`. A broken or repeated chain
  voids any corruption claim: custody that cannot be traced cannot
  corrupt by provenance.
- `maker_intent` — `protect|teach|dominate|heal|remember|conceal|
  weaponize|bargain|endure|warn|bind`.
- `corruption_rule` — `none` or `drift_if_<condition>`. There is no
  flat CRP value and `aff_CRP` is forbidden as a static tag.
  Conditional rows carry `drift_dark|witnessed` (Nightsister rows
  `drift_ichor|witnessed`): drift fires on the named condition,
  witnessed, and the engine computes any magnitude.
- `corruption_rate` — `none|faint|steady|hungry|ravenous|devouring`,
  derived from tier (D/C/B/A/S) and present only on conditional
  rows. Benign rows never gain corruption.
- `buffs` — 1–2 pipe-separated engine tokens, distinct per row;
  the supplied roster carries exactly two on all 75 rows.

Measured proof in the roster: **43/75 rows are `none`**, including
Sith-provenance ART-0011 (practice tablet) and ART-0043 (burial
urn); **32 rows are conditional**, of which 19 are non-Sith
(Nightsister ichor, Imperial, Hutt, unknown, Mandalorian). Sith is
not automatic corruption, and old is not automatic corruption.

## Roster shape

- Provenance types: sith 15, jedi 10, nightsister 9, mandalorian 8,
  hutt 6, imperial 6, rebel 5, tusken 4, independent 4, republic 4,
  unknown 4.
- The 5 samples are extended in place with stable IDs and
  provenance names: ART-0001 Heart of the Ilum Deep (S, jedi),
  ART-0002 Mask of the Korriban Overseer (B, sith), ART-0003 Ingot
  of the Broken Anvil Clan (B, mandalorian), ART-0004 Holocron of
  the Ossus Archivist (S, jedi), ART-0005 Cortosis Weave of the
  Bal'demnic Loom (C, independent). Flat `Sith <form>` naming is
  validator-forbidden; names carry owner, place or history.
- Named canon items exist once, at S, `loot_only`: Mask of Revan
  (ART-0071), Amulet of Marka Ragnos (ART-0072), Holocron of Darth
  Bane (ART-0073). Every row is `hand_placed`; nothing here enters
  gate loot pools or crafting.
- Every row has distinct engine-token `buffs` (1–2), a `drawback`
  (or `-`), an `attunement`
  (`touch|meditation|ichor_rite|trial|oath|study`), `learn_ref` /
  `counters` resolving to FRC-0001..0095 or ART IDs, and a
  `containment` (`open_carry|sealed_case|cortosis_lined_case|vault|
  kaelor_quiet_tier|ichor_ward|beskar_casket|archive_restricted`).
- `custody_class` is the Aegis Accord scale
  (`-|Cresh|Besh|Aurek|Aurek-Sealed`): 30 unclassed, Cresh 7,
  Besh 16, Aurek 16, Aurek-Sealed 6. A/S rows are always classed,
  `restricted_custody`, and never `open_carry`. Kaelor-relevant
  rows: ART-0034 (transfer vault key), ART-0040 (Quiet Tier chain
  link, benign endurance), ART-0062 (warden gauntlet,
  Aurek-Sealed).

## Wiring request (A-023, extended by A-026)

ChatGPT: (1) artifact acquisition/attunement verb consuming this
fixture or the sheet export, applying at most two buffs; (2) engine
evaluation of `corruption_rule` conditions against witnessed player
choice, with magnitude computed engine-side; (3) persisted 0–100
corruption track, portrait stages, NPC reactions and the 100%
whisper/cold/despair aura per
[artifact-corruption.md](artifact-corruption.md); (4) Aegis Accord
custody checks on transfer of classed artifacts and aura
escalation; (5) narrator artifact cards from `description` +
custody chain. Amend or override freely; Nathan retains canon,
tuning and scope.
