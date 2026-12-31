# Following a lead · 1.21.0

An old acquaintance remembers a rescue. Much later they hear that the same person threatened a dockworker. They can spend their next patrol checking the place where they last met. A correction can arrive first. The player can leave before the patrol starts, or walk past when the search has already ended.

## Running a scene

Run `python3 -B SGR.py pursuits demo` for five independent test histories. Use `python3 -B SGR.py pursuits --host` privately to see up to two possible meetings at this location. The same openings are in `spotlight --host`. Never show the host block to a player. An opening permits scene planning. It does not establish presence. Confirm attendance through the usual scene cast on a committed turn. When the actor enters, consult reunionLead, their saved impression, last exchange, time apart, private milestones and existing relationships. Narrate only what the scene can reveal. An opposing motive cannot declare an attack or supply dialogue for the player. Report disagreements in flags[].

## What the engine knows

- The existing social resolver supplies the listener's impression. The relevant record must cover intimidation or brutality learned after a shared encounter. Masked attribution cannot open a lead. Uncertain or conflicting attribution permits verification only. A delivered withdrawal or exclusion can end the search. A correction at its source cannot inform an absent listener by itself.
- A saved agenda, a qualifying personal objective or an established contrast with witnessed kindness supplies a motive. Missing evidence or motive leaves the world quiet. One private lead per actor is stored in world_sim.pursuits. The entry action, evidence and motive identify the lead. The same closed lead cannot restart on every tick. Legacy saves need no migration and earn no retroactive time.
- The search is local after [any necessary travel](transit.md). It requires a known NPC location matching a prior shared place and overlapping duty hours on both sides of the turn. Patrol, investigation, free and off duty qualify. Crew, unavailable actors, unknown geography, conflicting limits and incompatible shifts cannot create an opening. Earlier shared locations are never updated from the player's hidden position. Travel needs registered access. A meeting alone never causes damage or enables remote tracking.
- The default verification budget is 20 minutes. Independent sources can shorten the check. The opening lasts up to 30 minutes, bounded by the shift and the one-day lead lifetime. The clock is campaign time. The lead can wait, accrue search time, open, be missed, expire, be abandoned or end in confirmed contact. A natural encounter can also end a live search. All durations are provisional.
- The file-backed campaign owns these changes. Clients connected to this campaign must use its resolver. Standalone exercises do not advance this ledger.

## Quoting and committing

Inspect with `python3 -B SGR.py events`. A public offer already includes the eligible savings. To review the original quote use `python3 -B SGR.py traits efficiencies`. Use `python3 -B SGR.py events HANDLE` to get a request. Submit that exact request to preview, then commit only on player confirmation. A stale request requires a fresh offer. The engine checks the clock, equipment, location, eligible milestones and bank revision again. Replay returns the same receipt. Old receipts retain their original time.

A four-minute lift repair can fit three remaining minutes when Contingency planner and Field arbitrator both qualify. The active window closes normally. This timing change cannot award inventory, Force, currency, XP or affection. Portable public responses and NPC verification can settle minutes. Material and effort quotes stay in the lab.

## D-015 input contract

Use separate provisional JSON arrays under test/fixtures. For local_leads.v1.json supply LL001 through LL024 with id, goal, basis, site, duty, minutes, expected. Use saved goal tokens, existing impression bands, site same/elsewhere/unknown, duty patrol/training, nonnegative elapsed minutes and an expected state from the resolver or quiet. For intervention_time.v1.json supply IT001 through IT012 with id, template, engineering, social, interventions, remaining, expectedMinutes. Use the four live template IDs, nonnegative integer counts and null for an unavailable action. Include a validator and mutation cases. ChatGPT owns wiring and timing. Muse owns breadth.
