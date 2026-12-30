# SGR generation handbook for Muse and Meta

Start with the [current release catalog](../docs/SKILLS.md). It lists exact source, ordered inputs, original outputs, annotated code and contribution records. [Reusable project packages](../.agents/skills) carry the asset recorder and portrait references. [The workshop](../assets/workshop) preserves released revisions. This directory holds repository examples that can be reviewed without changing the player's game.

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

Inspect the resulting output/item.json, stamp.json, inputs and annotated source. Check balance before adopting any proposal. The draft never changes a live inventory, registry or loot pool. Its placements are proposals. Adding an item to a pool changes the odds for the other items.

The [imported tables](../docs/gear-import.md) are pinned to the reviewed revision. The spreadsheet compiler absent from PR #1 landed with the 2026-12-30 provenance refresh as `tools/gear_import.py`, with its pinned input at `test/fixtures/sheet_export.json` and stamp beside it; regeneration reproduced the registry and pools exactly, meta aside. This example still starts from the exported tables. For a new table version, create new input revisions, update the pins deliberately and preserve the prior example. Re-run the example to record its new stamp before updating the link.

## Planning changes

Consult [the shared roadmap](../ROADMAP.md) and related open PRs before creating another generator. Reuse recorded inputs and extension points. For data tables — owning-table map, row shapes, ID rules, sibling rows and validator usage — see [authoring SGR data](../docs/data-authoring.md).

## Complete game builds

See the [revision catalog](../docs/SKILLS.md) for preserved source and stamps. Rebuild Last Light with `python3 tools/flight_deck.py` and the portable host with `python3 tools/build_host.py`. Follow [the release procedure](../UPDATE-GAME.md) before publishing.
