# Ship and crew

Open /ship or /crew without spending time. Use the portable ship command or run `python3 tools/flight.py --save PATH`. The readout includes public crew, condition, and quotes for established routes. The Last Light exercise in [Flight Deck](SGR-Flight-Deck.html) runs on disposable state.

A recognized owned ship first receives full standard hull and fuel, class 4 drive and no assumed berth, hires or past voyages. Resolve a port visit in the story before authorizing local work. In that prior turn set context_pack.flight_board using confirmed facts, for example

```json
{"ship":"Modified light freighter","port":"Nar Shaddaa · Lift Nine","routes":{"Kamino":"region","Kashyyyk":"region"}}
```

Port must equal the scene location. Choose system, region or galaxy from established geography. Only board a known, available local recruit after they agree. Record crew_offer on the same NPC ID, for example `{"accepted":true,"roles":["pilot"],"pay":120}`. Hire consumes this offer. Release leaves earned skills and loyalty intact. Pilot training lowers risk, navigation reduces time, and engineering saves fuel and reduces repair cost. Quote tariff, wages, duration, fuel and risk before departure.

Use a flight proposal with the current expected_revision, checkpoint, unique action_id, one flight command, and a scene object with prose, objective and exactly six distinct choices. See tools/flight_deck.py for working examples. Review the preview and keep the seventh free input available. Commands use the following forms.

| op | Additional fields |
| --- | --- |
| hire | npc ID and role of pilot, engineer or navigator |
| release | role |
| upgrade | part of drive, shields, plating or tank |
| repair or refuel | none |
| depart | to and lane of standard, express or smuggler |
| respond | choice of evade, detour, escort, brace, wait or scan |

On interception, stop before arrival. Show the actual incident and six response costs. Discuss a write-in on its own terms. Ask before mapping an ambiguous request to a priced maneuver. A response finishes the remaining journey without paying wages twice. After arrival establish the destination board from local evidence. Never invent a berth, a route, a passenger or a hire to make a command work.
