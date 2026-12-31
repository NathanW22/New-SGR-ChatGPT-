# Versioned builds and recovery

Use the installed host from the release root. The engine owns every draw and compatibility check. Preserve the approved build, history, protected fields and observed gear. Never derive an ability or a reward from an archetype.

## Request v1

Send this JSON to the generation host on stdin. For development use `dart tools/generate.dart`. Only the trusted caller can request `--engine`. The public view gives visible scene information. The private receipt carries the version, draw policy and, for a Gate, equipment revision.

```json
{"day":3,"hour":17,"turn":0,"request":{"generatorVersion":1,"locationId":"LOC002","npcRequests":[{"reason":"Permit review","locks":{"faction":"JEDI","className":"Guardian","pathName":"Social"}}]}}
```

The Guardian lock resolves to CLS-02 and Social resolves to PTH-02. The public scene must never reproduce internal IDs, private tastes, unrevealed occupants or raw formula inputs. Consult `--options` before locking a value. For `--creation` put generatorVersion directly in the preview map and use pickNames or picks for two distinct compatible specialties. Secondary paths carry identity only.

Omitting generatorVersion preserves the unversioned request grammar and keyed draws. Accept integer 1 only when explicit. Reject fuzzy, missing or ambiguous names, mismatches with established IDs, incompatible factions and duplicate paths. For a missing sheet field run SheetRepair in preview first. Compare the proposal with established facts and location. Never mutate on read. Restore compatible IDs from exact recorded labels. A conflicting active slot rejects the entire room repair. Keep defeated slots, spent gear and injuries intact.

## Reproduce

Run from the source root with dependencies restored.

```sh
python3 skills/gear_contract_123.py --verify
dart skills/generator_compat_123.dart --verify
flutter test test/generator_compat_test.dart test/class_build_test.dart
```

The prior reference comes from 1.22.1 before changing the compiler. The fixture pins one full profile per class and every site by rank with seed 371. Replay verifies those serialized records and the compatibility cases. If a draw changes, review the cause, preserve the original fixture and version the new draw policy separately. For a new approved export run tools/gear_import.py, review its diff, then regenerate both gear pins together with skills/gear_contract_123.py and verify. A missing or mixed pair blocks v1 Gate previews. Legacy generation retains signature fallback. No partial spreadsheet may replace the approved source.
