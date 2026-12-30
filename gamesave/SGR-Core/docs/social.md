# Social memory in linked campaigns

## How it plays

Rin sees a counterfeit seal. She tells the player over a relay. The player can remember what Rin reported without ever seeing the seal. A guard in her contact list learns nothing until someone actually tells him. If someone promised to call Rin by midnight, the host resolves the call separately. Delivering a warning to the guard cannot keep a promise to Rin.

Open [Last Call](SGR-Last-Call.html) for a six-path exercise with an independent dispatcher and pier guard. Check their memories after each ending. The seventh choice prepares a narrator handoff for free text. The demo has no access to a live campaign.

## What the host does

1. Load the latest verified checkpoint and UI. For a returning NPC read their private perspective and check their sheet. Use the read-only commands below. Consult the existing agenda, any open obligations and only those specific experiences that support the proposed response.
2. Resolve the chosen action and identify the actual witnesses. If someone received only a rumor, keep it attributed. A known channel, a network link, an unanswered call or a plausible motive does not establish knowledge.
3. Add a top-level `social_updates` list to the normal turn proposal. Use stable IDs for every operation. Preview the complete turn, compare the results with the current scene, commit once and reopen the checkpoint. Never add a separate turn for memory bookkeeping. A read-only inspection does not refresh memory.
4. Keep private results off the player interface. Pick one earned callback if it matters to the current decision. Give six distinct actions and a seventh free choice. A draft, a possible future and a planned favor have no effect on a save.

```sh
python3 tools/social.py --save gamesave --actor dispatcher
echo '{"seed":"late-ferry"}' | dart tools/story_forge.dart --save gamesave --host --actor dispatcher
python3 tools/campaign_save.py --save gamesave preview --proposal turn.json
python3 tools/campaign_save.py --save gamesave commit --proposal turn.json
python3 tools/campaign_handoff.py --save gamesave resume
```

The actor and host commands return private information. Keep those results local. Story Forge supplies a proposed next move in the private contact brief. Check every proposed line against the selected actor. The generator does not replace the actor, establish an encounter or commit its idea.

## Example for a disposable Night Freight branch

The first list illustrates the social part of turn 1. Only include it if the scene has actually established the warning and obligation. Put it alongside the usual action ID, expected revision and changed records.

```json
{
  "social_updates": [
    {"op":"observe","id":"lamp","code":"GREEN_LAMP","witnesses":["pilot"],"text":"The quay light changed to green."},
    {"op":"report","id":"lamp-report","sender":"pilot","recipient":"dispatcher","memory":"lamp","route":"Lift intercom"},
    {"op":"promise","id":"callback","by":"pilot","to":"dispatcher","terms":"Call back before departure.","due_turn":4,"due_at":{"day":2,"local_time":"00:00"}},
    {"op":"motif","id":"lamp-on","code":"MOT_GREEN_LAMP","enabled":true}
  ]
}
```

A later turn with confirmed delivery can add the following. The dispatcher hears the pilot's claim. Her knowledge of the light remains secondhand.

```json
{
  "social_updates": [
    {"op":"receipt","id":"lamp-heard","report":"lamp-report","status":"delivered","acknowledged":true},
    {"op":"agenda","id":"hold","actor":"dispatcher","goal":"HOLD_LIFT","because":"lamp-heard"}
  ]
}
```

A callback has to happen independently. Add a resolution only when earned, for example `{"op":"resolve","id":"call-kept","promise":"callback","status":"KEPT","reason":"Rin answered the callback before departure."}`.

## Operations

| Operation | Rule |
| --- | --- |
| observe | Name each witness explicitly. Set shared to true only when the player witnessed the event and knows those people witnessed it too. The default is private. Use distinct uppercase codes for distinct memories. PC_SAVED_ME, PC_REFUSED_HELP and PC_BETRAYED_ME refer to the affected NPC. Use a neutral code for a bystander. |
| recall | Supply actor and memory, the event ID they actually recall in the scene. Refresh its place in memory without replaying its effects. |
| report | The sender must remember the specified event. A new report starts queued. Use a separate hop for every recipient. The host must verify the route exists. |
| receipt | Confirm delivered or failed on a later turn. Only a delivered message creates recipient knowledge. Record acknowledged only if the sender learned the result. For native calls, use the exact report key in the private ledger. An answered live call only establishes the request to connect. Record actual speech through separate scene operations. |
| promise | Set by, to, terms, a future due_turn and optionally a future due_at. Use day and 24-hour local_time. Resolve on or before the earlier deadline. The deadline turn or exact minute is the final opportunity. |
| resolve | Use KEPT, BROKEN or VOIDED with an explicit reason. Unresolved commitments expire automatically. An agreement is shared by its two parties. Only resolve an outcome they can establish. Never infer betrayal from silence. |
| agenda | Supply actor, goal and because. The supporting event must be in that actor’s own memory. A new goal replaces the active one. An absent goal is NO_AGENDA. |
| motif | Use a MOT_ code and a Boolean enabled flag. Toggle only on an established change. A motif supplies a recurring detail to the host. It conveys no knowledge by itself. |

Each actor holds 32 unique memory codes with event references in least-recently-used order. The event history retains original evidence, sender and action. Evicted entries cannot be forwarded without learning the information again. Open obligations persist independently. Keeping a commitment adds one to the recipient's assessment of the giver. Breaking it costs two, expiry costs one and voiding has no score effect. This directional measure ranges from −5 to +5. It helps the narrator decide whether to ask for proof. The original scores remain the starting values. See [actor decisions](actor-decisions.md) for directional changes, witnessed reactions, stated boundaries and plans on the campaign clock.

## Scope and recovery

The authoritative state lives in campaign_state.json under records.social. The updater and portable handoff rebuild social.json from it. Import uses documented knowledge, assigned reports and recorded objectives. Unknown subjects start without asserted knowledge. Migration creates no past promises and does not advance time.

The Python host adjudicates explicit social operations and elapsed minutes. Linked Flutter Play records relay attempts, processes turn deadlines, and reads shared evidence for Contacts and narration. It defers new commitments, delivery and mechanical changes to the host. The separate SQLite simulation continues to use its own rules. This release does not add a background service, cloud delivery or real messages.
