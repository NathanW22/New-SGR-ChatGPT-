# From a choice to a saved turn · SGR 1.11.0

Read the checkpoint before narrating. The director returns six suggestions for an active character and leaves the seventh slot for the player's own words. The original candidate list stays on disk until a new scene is committed. A load, inspection, proposed action or preview spends nothing.

## At the table

Run these commands from the extracted game. Choose only the player's requested action. These examples show alternative inputs.

```sh
python3 -B SGR.py resume
python3 -B SGR.py choices
python3 -B SGR.py choose 5 > intent.json
python3 -B SGR.py choose 7 "Watch the ramp from the reflection in the glass." > custom.json
```

Show the projected labels in order. Keep the approved controls. Include verified prices, duration and known risk in the corresponding suggestion when relevant. A zero here means no fixed charge was declared. Checks, exchanges and other mechanics can still incur costs. Keep the player's write-in verbatim. A natural-language intent requires adjudication. Check available equipment, distance, time, witnesses and authority before proposing its outcome. Never use paraphrasing to bypass a restriction.

Use `choices --host` privately to inspect rejected candidates, supporting records and event IDs. Private data may include unobserved actors. Never display it or send it to a narrator provider. A departure estimate is historical. Only an established deadline can expire an offer. Resolve an interruption before opening another scene.

## Resolve one authorized choice

Keep every field of the chosen JSON. Add one top-level `outcome` object with a `scene` containing public prose, objective and six distinct next choices. Add optional replacements after those six for ordinary scenes. Tie every option to a concrete story consequence. Examples include a lead that goes cold, a witness who can vouch for the player or a safer but slower way into a building. Avoid six variations on the same tactic.

1. Follow the resolver. A story turn may carry verified world, social, progression or appearance updates in the existing formats. A check requires a matching first progression operation. A combat maneuver supplies action, movement, bonus and reaction. Add the active foe ID privately and submit the combat operation through progression. An exchange goes through the faction ledger. Never edit XP, credits, inventory or knowledge directly in the decision.
2. Flight uses the selected route or response and exactly six next labels. Supply only prose, objective and choices for arrival. The flight ledger owns wages, fuel, incidents and the actual arrival time. An interception can replace arrival prose and stop the trip. Inspect options spend nothing.
3. For a relay, extract `decision.relay` into request.json. The example is a callback draft. Review the intended mode and recipient with the player. Use `python3 -B SGR.py relay --request request.json` then add `--commit` only for a confirmed request. A callback attempt establishes no reply.
4. Gate, pending and review intents require the responsible host to resolve the outstanding situation first. Do not commit them as ordinary scenes. Use the existing specialized proposal protocol for Gate room transitions, mission changes, equipment, new NPCs and other record changes outside this wrapper. A custom maneuver during an interruption must pass the same owner checks.
5. Preview the completed decision. If the adjudication contradicts the draft, revise the draft and preview again. A confirmed decision uses the same JSON and its returned preview ID. The ID detects changes to the proposal. It is not an authorization mechanism.

```sh
python3 -B SGR.py preview intent.json
python3 -B SGR.py commit intent.json PREVIEW_ID
python3 -B SGR.py campaign_check
python3 -B SGR.py resume
```

The writer rechecks the checkpoint and decision inside its lock. Exact retries use the action ledger. Editing an already committed payload fails. After any new checkpoint discard older suggestions. Repack and verify the whole game for transfer.

## Authoring an ordinary scene

Attach constraints to the exact visible label inside the new scene. This fragment illustrates two candidates.

```json
{
  "action_requirements": {
    "Open the service hatch": ["Maintenance key"]
  },
  "action_rules": {
    "Open the service hatch": {
      "location": "Lift Nine",
      "minutes": 3,
      "expires": "Day 2 03:00",
      "risk": "The watch changes at three."
    },
    "Book the night crossing": {
      "resolver": "flight",
      "to": "Kamino",
      "lane": "standard"
    }
  }
}
```

Use nonnegative integer minutes and credits for a declared local cost. A deadline includes its final minute. Use actor_id for a confirmed local character or an identified relay recipient, mission_id for an active mission, promise_id for an open player commitment and faction for a public standing name. Record an event_id for private review. Mark a private rule as private. Never place confidential details in a public label or risk description. Drop expired scene rules when writing the next scene.

Current encounters override other offers. Within an ordinary scene linked missions and timed opportunities precede promises, faction consequences and local options. Earlier deadlines break ties within a group, followed by saved order. Spare candidates fill gaps. The director checks explicit constraints and common tracker, relay and departure phrases. It cannot infer every prerequisite from prose. Review the final options against the story before presenting them.

The shared implementation lives in lib/core/action_director.dart. tools/decision.py binds selections to the save and delegates resolution. Run test/action_director_test.dart and tools/test_decision.py after changes, especially when adjusting flight prices or combat moves.
