# Living portraits · 1.16.0

An appearance belongs to a saved identity. The player's view follows observations, including when the observation happens several turns after an injury or change of clothes.

## During play

1. Use the normal [scene workflow](simulation.md). Confirm what the player can actually see. Record any physical changes through appearance_updates on the reviewed action. Only mark observed when warranted. Use the actual action ID for the origin_action of a new injury or implant. Keep earlier records and mark healed or removed items instead of deleting their history.
2. In the extracted game use `python3 -B SGR.py portrait` for the player or `python3 -B SGR.py portrait circle-sera-dain` for a known contact. The read-only result includes the checkpoint, last sighting, visible revision, observed equipment, visible injuries, implants and condition. Up to six distinct saved IDs can be inspected together. A masked or unknown contact cannot be inspected through an identity lookup.
3. Use `python3 -B SGR.py portrait --host circle-sera-dain` locally for the file or generation request. Keep local paths, hashes and source records private. When status is cached, reuse the verified PNG. When pending, a capable host may render a new image from the returned request. A text-only host should describe visible facts and leave the artwork pending. Do not use a prior portrait as the current image.
4. For a new render use the [portrait production procedure](portrait-production.md). Save the exact call that ran, its inputs and the original PNG. Attach through the existing appearance tool with the current fingerprint and source. If the subject has changed since the request, refresh the plan. Attaching artwork never spends a turn or changes a gameplay attribute.

## What carries over

The planner checks campaign artwork first, then the shipped contact index and archived image digest. A new adult portrait can use the same person's prior observed artwork for identity continuity. This can be either a campaign image or a verified contact tile. The archive retains the styling reference and identity contribution separately. A disguise suppresses facial references and underlying kit. Removed and healed marks stay in the records and leave the current view. A scar that remains visible needs its own supported record.

Contacts shows these fields within the existing Appearance tab. Python, the offline export and Dart read the same observation rules. Hidden turns do not count as player sightings. A later sighting with no visible change can refresh the observation turn without making another portrait. Pre-1.16 saves start from the last known revision as observation one. Their earlier private history is preserved. No sighting is inferred on upgrade.

## Example

A mechanic is hurt while the player is away. The dossier still shows the previous portrait. Two turns later the player sees a bandaged hand. The appearance tab records the turn they met and the bandage. It cannot identify the assailant or when the injury happened. After healing, remove the bandage from the visible brief while keeping the original injury in the ledger.

## Verification

From the engine directory run `python3 -B -m unittest discover -s tools -p test_portrait_view.py` with Dart installed. Check the [release assessment](engine/1.16.0.json) and [catalog](SKILLS.md) before changing shared fields. This release supplies portrait selection, display and rendering instructions. It does not add a background rendering service.
