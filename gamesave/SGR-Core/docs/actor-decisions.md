# NPC decisions on the campaign clock · 1.12.0

An NPC can start a shift while the player is elsewhere. An agreed message can leave a desk during that shift. Until delivery is confirmed the intended recipient knows nothing new. A relationship can change in one direction while someone else remembers the same encounter differently.

## Read the room

From an extracted game, run `python3 -B SGR.py actors --host` locally. Append one NPC ID to limit the view. Read the selected actor before writing their scene. Never publish this output, feed it to a provider or use one actor's perspective as another's. For draft dialogue also use Story Forge with `--host --actor ID`. Its private guidance includes active goals, the last recorded activity, recent reactions and stated limits.

The private view computes the current and next shift from world_schedule or dossier Schedule. Times are campaign minutes measured as day × 1440 plus local minutes. A shift includes the start and ends before the next shift begins. Rest, obligations and active goals inform the suggested intent. A gap in the schedule stays unknown. Reading the view never advances the clock. A shift alone establishes neither location nor a witnessed event.

Use the existing [action protocol](action-director.md). Add operations to outcome.social_updates in a reviewed decision, or social_updates on a legacy proposal. Keep the six projected actions and free input intact. After preview check decisions against the timeline and inspect any impact on available actions. Commit only the confirmed proposal, validate and reopen the save.

## Two shifts, one warning

Example for a disposable scene with a dispatcher on watch at 00:01 and a runner on dispatch at 00:04. They know each other through a recorded contact link. The runner has an established yard channel. Use actual IDs, activities and causes in a live campaign.

```json
[
  {"op":"observe","id":"lamp","code":"SIGNAL","witnesses":["dispatcher"],"text":"The quay lamp turned green."},
  {"op":"observe","id":"seal","code":"SEAL","witnesses":["runner"],"text":"The cargo seal is cracked."},
  {"op":"plan","id":"warn","actor":"dispatcher","because":"lamp","activity":"watch","at":{"day":2,"local_time":"00:01"},"goal":"VERIFY_SIGNAL","recipient":"runner"},
  {"op":"plan","id":"inspect","actor":"runner","because":"seal","activity":"dispatch","at":{"day":2,"local_time":"00:04"},"goal":"CHECK_MANIFEST"}
]
```

Only schedule plans supported by that actor's memory and an established motive. A plan must be in the future when recorded. The host resolves crossed times in order during a committed turn. Losing the memory, leaving the shift, becoming inactive or replacing the goal can stop a plan. Do not invent past work during save migration. The same actor cannot start two plans at one minute.

A plan changes the private goal once. It cannot grant credits, move a character, settle a mission or create an eyewitness. An optional recipient queues the remembered fact only if an established connection and available channel still exist. Inspect the outcome under plan:warn and the outgoing report under message:warn. A missed opportunity stays in the decision history. No message is sent outside the game.

On a later turn with evidence of delivery use `{"op":"receipt","id":"heard","report":"message:warn","status":"delivered"}`. The receiver can now attribute a claim to the dispatcher. A failed receipt is terminal and adds no memory. Forwarding requires another recorded hop. The runner's own plan can still proceed regardless of the warning.

## Record a relationship change

First establish an actual interaction. Then record the responding NPC's reaction in the same transaction. The following example assumes a witnessed rescue that both parties acknowledge.

```json
[
  {"op":"observe","id":"cover","code":"PC_SAVED_ME","witnesses":["pilot","dispatcher"],"shared":true,"text":"The pilot pulled the dispatcher clear of the closing hatch."},
  {"op":"interaction","id":"cover-response","actor":"dispatcher","other":"pilot","because":"cover","response":"BACKED_UP","shared":true}
]
```

Use shared only when the player knows the reaction. A public reaction requires a shared observation or a direct promise resolution involving the player. For NPC pairs use shared false. Only direct participants can react. A queued report, secondhand claim, elapsed time or missed deadline cannot establish this interaction. One source supports one reaction per direction. A separate event must support any separate change.

| Response | Recorded effect |
| --- | --- |
| BACKED_UP | Trust +4 and loyalty +3 |
| CONFIDENCE_BROKEN | Trust −8 and loyalty −4 |
| FAIR_DEAL | Respect +3 and trust +2 |
| OUTMANEUVERED | Rivalry +5 and respect +1 |
| TRUCE | Rivalry −6 and trust +1 |
| SHOWED_INTEREST / LOST_INTEREST | Attraction +3 / −4 for confirmed adults |
| SET_LIMIT / LIFT_LIMIT | Set or lift the named scope without modifying a score |

A boundary requires an explicit statement. Add scope CONTACT, PERSONAL_QUESTIONS, FLIRTING or VISITS. Honor the limit in narration and in new suggestions. CONTACT blocks outreach. A disclosed CONTACT limit also pauses the contact button and removes verified relay suggestions until lifted. Lifting requires a later cause from the same actor with the same audience. Attraction never implies permission. Never assign the player's feelings.

Contacts display the known changes only for identified contacts. Scores use the original baseline and clamp after each change between 0 and 100. Where a baseline is missing, keep the direction and event without inventing a number. The original reliability system for commitments remains separate.

## Ownership and testing

The authoritative social event ledger holds plans, decisions and reactions. Old saves need no new values until a real event occurs. Reopening and menu use never replay events. The Python campaign writer processes elapsed time and interactions. Native Play reads the resulting state and enforces contact availability. Other limits require narrator judgment. Existing [social operations](social.md) remain available.

Run `python3 -B -m unittest discover -s tools -p 'test_social_life.py'` from the engine root. The tests compare the native and exported contact records, exercise midnight crossings, check failed reports and verify preview, retry and rollback behavior.
