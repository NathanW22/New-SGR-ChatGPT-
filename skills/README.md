# SGR generation handbook for Muse and Meta

Start with the [current release catalog](../docs/SKILLS.md). It lists exact source, ordered inputs, original outputs, annotated code and contribution records. [Reusable project packages](../.agents/skills) carry the asset recorder and portrait references. [The workshop](../assets/workshop) preserves released revisions. This directory holds repository examples that can be reviewed without changing the player's game.

## Length and width

ChatGPT makes the game **longer**: systems, mechanics, verbs, progression and roadmap milestones. Muse makes the game **wider**: content, tables, coverage, variants, fixtures, validation and polish inside those systems. Skills are where the two set each other up. A length skill publishes a schema, seam or hunger list; a width skill fills it, proves coverage and guards it with the validator. If work needs a new verb, width ships spec + fixture and flags the seam instead of building the system.

Shared invariants for every skill in this folder:

- The engine calculates every formula and derivative; the AI uses results and bands only, never invents or reverse-engineers numbers.
- Disagreement becomes a narrator flag for development review, never a silent override.
- Provisional data stays in fixtures until receiving code exists; extend data in its owning table.
- Canon locks hold in generated content: the Force, never magic; Nira Sol (CIV003) is a yellow Twi'lek; no Vader label without in-story proof; never player-character speech; corruption by provenance; Aegis Accord; secret locations stay secret on every surface.
- Private campaign inputs stay private. A draft, fixture or generated asset has no authority to change campaign state.

## Which skill fits

| Task | Skill |
| --- | --- |
| Preserve/record any generated asset or revision | `$sgr-asset-workshop` ([package](../.agents/skills/sgr-asset-workshop/SKILL.md)) |
| Character portrait in the master style | `$sgr-portrait-art` ([package](../.agents/skills/sgr-portrait-art/SKILL.md)) |
| Draft one compatible gear variant from a template | [`gear_variant.py`](gear_variant.py) + [example](examples/gear-variant/0ed47e2c4d9b8c3185fc5fc7be4c367982bc9c647cba2e0516a0edb418c721d1/SKILL.md) |
| Compile a whole canonical table / loot pools / conversion fixture | [Width · table generation](width-table-generation.md) |
| Guard new or filled data with checks that bite | [Width · validator extension](width-validator-extension.md) |
| Fill seed, roster, story, catalog, card or lore corners in voice | [Width · content completion](width-content-completion.md) |
| Cut narrator tokens, move formulas/state to the engine, deep-scan | [Width · context audit](width-context-audit.md) |
| Investigation hook bank | [`investigation_bank_1200.py`](investigation_bank_1200.py) (authored rows, byte-verify) |
| Roster correction recipes | [`corellia.py`](corellia.py), [`roster_spelling.py`](roster_spelling.py) (immutable-source transforms) |

Exact recipes (`*.py` here) are preserved generation code: do not edit one to improve it in place, because its stamp and example pin those bytes. Sharpen the surrounding guide, or record a new revision through the workshop. Method guides (`width-*.md`) are living instructions and should be edited as the methods improve.

The active roster uses [roster_1161.py](roster_1161.py) with [its pinned amendments](roster_1161.json) over the archived 1.16.0 seed. Run `python3 -B skills/roster_1161.py --verify`. [Current targets](../docs/width-targets.md) identify the next fixtures.

## Repeat a generation

1. Match the requested output to a released recipe. Read its SKILL.md and stamp.json. Verify the catalog with `python3 -B tools/skill_index.py`. Review the live source and compare it with the preserved version before execution.
2. Reproduce the baseline in a clean working copy using the recorded tool version and method. Match the output hash for deterministic builds. For artwork keep the accepted original, precise request and input order. Record any unknown model settings honestly.
3. Lock what must stay consistent. Change only the intended fields. Use the actual saved character, outfit and last observed appearance where relevant. Keep private inputs in the save. A draft has no authority to change campaign state.
4. Save the actual code, request, inputs, output, dependency versions and revisions used. Describe each contribution. Use the [recording procedure](../docs/workshop.md). Preserve older revisions and mark external data as imported if its producer is missing.
5. For every new or changed generator, commit its guide, source, example and verification in the same PR. Refresh the release catalog and any example links. Run the example check below, then the [pre-merge checks](../docs/merge-policy.md) on the combined branch. Resolve Meta additions against Muse's established behavior before merging.

## Example · Create a compatible gear variant

The [Breakwater Scout Rifle](examples/gear-variant/0ed47e2c4d9b8c3185fc5fc7be4c367982bc9c647cba2e0516a0edb418c721d1/SKILL.md) is a draft. The [exact script](gear_variant.py) copies a non-unique source item's mechanics and proposes its existing rank, role and weight placements. It keeps two-handed restrictions, tier, aim and damage unchanged. It rejects duplicate IDs, duplicate names and named templates.

From the repository root, reproduce the example or substitute a copy of [brief.json](brief.json) with another template, new name, ID, description and lore.

```sh
python3 -B skills/gear_variant.py --verify
python3 -B skills/gear_variant.py skills/brief.json --out /tmp/sgr-gear-review
```

Inspect the resulting output/item.json, stamp.json, inputs and annotated source. Check balance before adopting any proposal. The draft never changes a live inventory, registry or loot pool. Its placements are proposals. Adding an item to a pool changes the odds for the other items. Before adoption, run the [table-generation](width-table-generation.md) collision/accounting checks and add [validator](width-validator-extension.md) coverage for the new name in every namespace it joins.

The [imported tables](../docs/gear-import.md) are pinned to the reviewed revision. The spreadsheet compiler absent from PR #1 landed with the 2026-12-30 provenance refresh as `tools/gear_import.py`, with its pinned input at `test/fixtures/sheet_export.json` and stamp beside it; regeneration reproduced the registry and pools exactly, meta aside. This example still starts from the exported tables. For a new table version, create new input revisions, update the pins deliberately and preserve the prior example. Re-run the example to record its new stamp before updating the link.

## Planning changes

Consult [the shared roadmap](../ROADMAP.md) and related open PRs before creating another generator. Reuse recorded inputs and extension points. For data tables — owning-table map, row shapes, ID rules, sibling rows and validator usage — see [authoring SGR data](../docs/data-authoring.md). Length work that opens a new surface should declare its hunger here or in the PR: table, shape, vocabulary, target counts and acceptance check. Width work that fills a surface should report coverage before/after and the validator section that guards it. That exchange — hunger declared, coverage proven — is the weave.

## Complete game builds

See the [revision catalog](../docs/SKILLS.md) for preserved source and stamps. Rebuild Last Light with `python3 tools/flight_deck.py` and the portable host with `python3 tools/build_host.py`. Follow [the release procedure](../UPDATE-GAME.md) before publishing.

## Trait framework · 1.20.2

[1.21 trait authoring and compiler](traits-121.md) · D-014

See [public incident rotation](public-rotation.md) for the incident compiler and paired efficiency inputs.

For independent travel use [the route contract](../docs/transit.md) and tools/transit_demo.py. The portable-host archive records the resolver, scenario source, rules and validation tests.

For the 1.22 creation menu run `python3 skills/class_options_122.py` and then repeat with `--verify`. The class-options-1220 recipe pins four fixture inputs, the role and path preferences, and the generated Dart output. Use [the preview contract](../docs/creation-defaults.md) and [the returning contact rules](../docs/reunions.md).

Use [generator compatibility](generator-compat.md) for deterministic draws, versioned build locks, equipment integrity and preview-only repair. Use [native campaigns](native-campaign.md) to check the local selector.

[Device exchange](device-exchange.md) covers device-exchange-1240, both picker adapters, the shared codec and the D-020 coverage generator.
