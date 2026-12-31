# Independent journeys · SGR 1.21.0

A dispatcher has promised to take a package to the mail depot. Halfway through that shift, a witness identifies someone the dispatcher once trusted at the customs lift. Does the dispatcher go back? The answer depends on the promise, the witness, duty hours and a real way back. Even if the dispatcher gets there, the lift may be empty.

Try `python3 -B SGR.py transit demo` in the portable game. Four isolated histories show a meeting, a closed link, a correction and a missed opening. The demo cannot write to the current save.

## Author once, simulate on committed turns

Register only confirmed transport access and actual commitments. The file campaign and clients committing through it use the same resolver. Place identifiers must match the saved locationId or, if absent, location. Preserve exact spelling. Both endpoints must already make sense in the story. A route never proves that a person has a reason to travel, that the PC is there, or that anyone has recognized a suspect.

This fragment belongs in a normal preview proposal. The demo dispatcher is already at the first stop.

```json
{
  "world_updates": {
    "transit": {
      "passages": [
        {"id":"outbound","origin":"Nar Shaddaa — Customs lift 6","to":"Mail depot","mode":"walk","riders":["dispatcher"],"open":true},
        {"id":"return","origin":"Mail depot","to":"Nar Shaddaa — Customs lift 6","mode":"walk","riders":["dispatcher"],"open":true}
      ],
      "trips": [
        {"id":"night-run","actor":"dispatcher","to":"Mail depot","purpose":"work"}
      ]
    }
  }
}
```

- All three update arrays are optional. Omit the transit block on ordinary turns. Passage and trip IDs start with a lowercase letter followed by up to 47 lowercase letters, digits, underscores or hyphens. A route has one direction. Its rider list is an explicit permission list. Use a new ID for a new service. Close or reopen by sending the exact same row with open changed. A newly opened link earns no time before confirmation. A closure suspends progress on that leg. A separate committed reopening permits later continuation.
- A personal trip represents an established work obligation, appointment or return. Pick work, appointment or return. Cancel by sending `{"world_updates":{"transit":{"cancel":["night-run"]}}}`. A trip starts on a later advance. A personal commitment takes priority for its full turn. A new commitment cannot interrupt a rider mid-leg. The final stop never settles the job or grants XP. Use the existing job resolver separately.
- A pursuit needs no trip request. The engine checks the listener's own motive, evidence, prior contact, limits, duty and reachable last shared place. Uncertain accounts permit verification only. A correction must reach the listener. A withdrawn lead clears unfinished travel at the last confirmed stop. A lead cannot move to the player's secret location. Unknown geography waits. Crew, unavailable actors, unconfirmed identities, protected characters and Gate assignments do not start travel. A rider cannot appear in a scene or work another job while between stops.
- Travel uses the shortest published duration across open authorized links, with stable ID tie breaks. Ordinary walking costs 30 minutes. A tram costs 15, with a 20% chance of a five-minute hold. A shuttle costs 180, with a 20% chance of a 30-minute hold. These are provisional engine settings in tools/transit.py. A passage represents access already paid for. It never charges the player or moves their ship. The hold is fixed per rider, purpose and edge. Never roll, price or calculate in prose.
- The engine checks training from the last committed career record. An experienced pilot can save time through transfer timing. A stronger stage replaces the earlier method. A qualifying contracts milestone can combine with the flight method. At most one single and one paired rule can reduce the base by up to 25%. Delays remain intact. Departure pins the bank, rule IDs, price and hold. Partial travel resumes at the pinned cost. No retroactive training.
- Time accrues only over overlapping patrol, investigation, free or off duty intervals on both sides of the turn. A reserved rider skips simultaneous career and job settlement for that turn. On completing a pursuit route, only remaining duty time can fund a local search. No meeting is guaranteed. An absence or expired window remains possible.

## Narrator boundary

Consult `python3 -B SGR.py pursuits --host` privately for at most two possible openings. Check the actual cast before speaking for an NPC. After a confirmed entry, `spotlight --host` may include a compact journey hint under reunionLead. Use it as a reason for behavior. The hint cannot establish guilt, authorize violence, identify a witness or grant the player access to a route ledger. Never disclose hidden travel history in a public menu.

Example after a verified delay and confirmed arrival. The dispatcher sets a creased transfer slip beside the counter. “I had a whole ride to decide whether I wanted your answer. I still do.” Let the player choose whether to answer.

## Storage and verification

world_sim.transit v1 owns routes, plans and in-progress legs. Each completed leg produces a private arrival receipt in world_sim.events. locationId tracks the last confirmed stop. The public contact card remains separate. A legacy save without this block remains valid. New work starts with confirmed updates. No past journeys are manufactured. Preview and replay use the normal campaign transaction ID. Validate the snapshot before projecting it.

Run `PYTHONPATH=tools python3 -B -m unittest test_transit test_pursuits test_rotation test_trait_lab`. Replay the disposable demo and check that only the confirmed meeting has a reunion cue. Standalone maps and offline story exercises do not simulate this ledger.
