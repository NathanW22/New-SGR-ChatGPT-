# Star Gate Runner · AI generator guide · 1.5.1

Read [Story Forge](story-forge.md) before drafting new encounters and [Asset Workshop](workshop.md) when creating any media or other reusable assets.

Use [portrait production](portrait-production.md) when the compiler creates a character and [living world](living-world.md) before advancing time.


**Update game** — When the player says “update game” and attaches the SGR release ZIP, pause gameplay. Follow [UPDATE-GAME.md](../UPDATE-GAME.md) to validate, back up, install, rebuild and reconcile the current save. Never treat this command as a story action.

Read [ambitions and hiring](ambitions.md) when adjudicating an NPC goal or a paid offer. Keep existing goal locks and earned advancement. Inspect funded work before promising an outcome.

## Standing instruction for every returning NPC

**Find the original sheet by ID before creating anyone. When a sheet lacks required fields, lock everything already established, use the same NPC generator to fill the gaps, check the proposed additions against the current story, then update that same sheet.** If the story and the proposal disagree, preserve the existing record and withhold the additions. Never create a second version of the person to resolve a conflict.

1. Check the campaign record, roster, local NPCs, active Gate and committed scenes. Distinguish an actual missing value from a fact the player has yet to learn. Respect protected paths, empty inventories, zero balances, negative answers and deliberate mysteries.
2. Lock identity, species, age, homeland, affiliation, branch, initiation stage, path, profession, training, injuries, relationships, history, property and custody. Preserve every existing field, including extensions the compiler has never seen. The original seed is stable. A known result takes precedence over a seeded default.
3. Request completion for the **original local ID** when the engine flags `needsCompletion` or a real omission becomes relevant. Skip `reviewRequired` records until the conflict is resolved. Do not use hidden or redacted fields as evidence of a defect. A partial scene card is normal.
4. Compare the result to the character’s age, voice, established conduct, role, place, timeline, debts, injuries, belongings, witnesses and last scene. Check faction restrictions, rank and training. Verify that a new detail explains existing events without rewriting them. Ask what the character could plausibly know, possess and do right now. A rumor is evidence that someone said something. It does not prove the claim.
5. Approve only the IDs that pass. Leave any conflicting proposal out of the narration and approval list. An unresolved detail may remain unknown. The engine commits accepted repairs with the scene, records the changed field paths, reason and turn, and rejects stale writes. A repeat check on the completed sheet should produce no changes.

Example — A returning guide has a scar, a spouse, no money and an empty pack. A prior scene identifies her occupation. Keep the scar, marriage, zero credits and empty pack. Recover her occupation from the scene. If the roll assigns her a posting that conflicts with the story, withhold the proposal. She cannot suddenly lend the player the scanner she gave away.

## How to request a repair

In Flutter AI Play the first response can be a request instead of the finished scene. Copy IDs from `localNpcs`. Request up to four repairs in a turn.

```json
{
  "locationId": "LOC005",
  "npcRepairs": [{
    "id": "local-1",
    "reason": "The survey guide has returned to identify the damaged stakes.",
    "facts": {"class": "Gate Engineer"},
    "evidence": "Vara works as a Gate Engineer."
  }]
}
```

Omit `facts` and `evidence` when the record supplies every known lock. A new story lock can name species, homeland, class, age, stage or sex. It needs a verbatim excerpt from recent committed prose containing the name and supplied values. The engine checks the text. The narrator checks its meaning, speaker, chronology and reliability. Do not treat an example, hypothetical, disguise or player intention as evidence.

Review `repairCandidates` privately. For the final response add `"approvedRepairs":["local-1"]` alongside `prose`, `locationId`, `objective` and six distinct `choices`. An absent or empty list accepts nothing. The player always has a seventh write-in action. Do not describe a database repair in the fiction.

The engine checks structured constraints and preserves known fields. The narrator remains responsible for interpreting free-form story continuity. If earlier prose is unavailable, retain the uncertainty. Only the saved generated NPC registry accepts these repair requests. Authored canon, sparse offline contacts and the PC have their own records. Gate inhabitants use the automatic room check below. Never invent missing canon facts or override player choices.

## New characters and Gates

Use a new NPC when a meaningful person is needed and no existing person fits. Give one observable reason for being here. Choose only story-required locks from `generatorOptions`. Use `NONE` for unaffiliated people. Choose an initiation stage only when appropriate. Do not prescribe private preferences. A new Gate is appropriate when a breach actually enters the story. Reuse an active local Gate. Omit any unknown locks.

```json
{
  "locationId": "LOC005",
  "npcRequests": [{
    "reason": "The survey crew lost its guide at the tree line.",
    "locks": {"faction":"RUNR","class":"Gate Engineer","stage":"Initiate"}
  }],
  "gateRequest": {
    "reason": "The survey stakes began ringing in sequence after sunset.",
    "locks": {"rank":"S","classification":"Nexus","size":"Large","entityType":"Force-altered entity","bleeding":true}
  }
}
```

The request can include up to four new NPCs and one Gate alongside repairs. The engine owns seeds, location validation, day, hour, rewards and combat state. Never send a player level, enemy list, boss, inventory or custom stats. Unsupported and incompatible locks fail before a scene commits. A request adds one narrator round trip. A normal scene uses one call.

* The compiler builds the complete roster at spawn. Rank, site, hazard, formation, time and breach conditions shape it. The elite previews the guardian’s family. Sentient defenders retain character sheets. Other forms use anatomy, components, anchors or field residue. Equipment comes last.
* Keep an open Gate at the threshold. Inside, narrate the returned room, visible enemies, equipment and tells. The player uses the Gate controls to commit actions. Reconcile the next turn with `lastResult`. Never reveal future rooms or the guardian early. Never award inventory or mechanically resolve a fight through prose.
* An active inhabitant with a partial sheet uses its original Gate ID, room, slot, role, family and seed. The engine checks the room before resolution and on entry to a new room. Existing wounds, phase, health and item custody survive. An absent inventory stays empty. Missing actors and defeated actors stay out of the repair flow.
* If a record has no inventory history, a proposed civilian loadout is unconfirmed and ineligible for recovery. Existing inventories, including empty lists, stay intact. Never restore lost or transferred equipment from a starting loadout.

## Local tools for a host or developer

Run these from the extracted project root with Dart. The commands are read-only previews. Only the game’s validated scene transaction writes a campaign save.

```sh
dart tools/generate.dart --options
dart tools/generate.dart < examples/repair.json
dart tools/generate.dart < examples/dathomir.json
dart tools/generate.dart --dossier < examples/dathomir.json
dart tools/generate.dart --engine < examples/repair.json
```

Use default output for the narrator. Keep `--engine` and `--dossier` local to a trusted host. They include private sheets or future discoveries. The 35-section dossier accepts an optional top-level `subject` containing an inhabitant ID. A preview needs the host's actual day, hour, turn, current residents, known names, committed prose and active Gate status to mirror a live scene. A chat without the runtime can follow these editorial rules but cannot change the save.

## Gear Browser generator

The third shared generator sits beside the NPC/Gate generator above: `tools/gear_browser_export.py` bakes the Gear Browser dataset (every sheet row in the pinned export, crafting included, for search and tier/sheet browsing) and its Roll loot pools into `test/fixtures/gear_browser.v1.json` (gear.browser.v1), regenerated from the same pin as the gear registry and gate loot pools. The sheets stay canonical and the dataset is a derivative of the pinned export; counts, revision and sha256 come from the stamp, never from constants in the tool.

```sh
python3 -B tools/gear_browser_export.py --options
python3 -B tools/gear_browser_export.py --roll gear-browser-example --count 3
python3 -B tools/gear_browser_export.py --roll SEED --tier C --pool SGR_Weapons
python3 -B tools/gear_browser_export.py           # regenerate the fixture
python3 -B tools/gear_browser_export.py --check   # fail if it drifts
```

See `examples/gear_browser.json` for the example roll request. A roll is a read-only preview: seed in, result out, reproduced exactly from the same seed, pool, tier and pin, and it never touches a save or grants loot. Named/legendary items are excluded from every roll pool (unique loot, hand-placed, as in the gate loot pools); crafting recipes are browsable and never loot. Only the engine's validated scene transaction awards an item.

## Portable lookup and preview

The Gear Browser indexes 1,173 rows in nine sheets and hides locked future identities from search. Try `python3 -B SGR.py gear --search dagger --count 3` or `python3 -B SGR.py gear --roll cargo --pool weapons --tier C --count 3`. Run `python3 -B SGR.py gear` for filters. Each preview returns at most 50 rows and grants nothing. Only 537 items qualify. Named items stay hand-placed. Abilities, recipes and five historical artifact samples remain searchable for reference.

The native Linux command `tools/sgr-host-linux-x64 gear` accepts the same arguments with Python 3 installed. Searches include names, descriptions, IDs and tags. Use the same case-sensitive seed and pinned revision to replay a draw. Draws are independent and may repeat. The authoring command without arguments rebuilds the fixture. Both game entry points are read-only.

### Sourcing review

The ten A-024-S proposals stay in test fixtures. Current Gate draws still use 1,429 entries. The 1,515-entry proposal needs its own migration and replay tests. The validator checks all 75 placements against artifact_provenance.v1.json. Named mod recipes RCP-0355 and RCP-0375 are absent from the current recipe pin. Do not craft them. Duplicate target IDs, socket mismatches and missing high-tier options remain recorded for content review.
