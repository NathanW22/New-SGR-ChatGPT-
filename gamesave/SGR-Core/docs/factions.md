# Faction contracts · SGR 1.8.0

## At the table

Use `/factions` or Galaxy to check confirmed standings. On the campaign host, run `python3 tools/factions.py --save gamesave` for local prices, affordability and introductions. Reading the list costs nothing. Neutral organizations stay off the public ledger until there is a recorded relationship. Each of the 24 named NPC factions has its own influence balance, contract history and signature item. Standing describes access. Membership, alignment and NPC loyalties stay independent.

When the player earns an offer, explain who is paying, what counts as delivery, what failure means, the fee and any publicly opposed signatory. Offer a meaningful alternative, such as turning the job down or renegotiating. Keep six distinct options and a seventh write-in. Never tell an uninvolved faction about a private deal. Use social memory for secret knowledge and actual witnesses. Only an explicitly acknowledged opponent receives public fallout here.

## Settle an offer

Record the terms on an active mission or active Gate in an earlier committed scene. Use the exact faction IDs in [the NPC name index](../tools/faction_names.json). Set the risk once. The following mission has one public opponent.

```json
{"id":"berth","status":"active","kind":"faction","faction_contract":{"sponsor":"WAYF","opponent":"MERG","risk":"sensitive","fee":700}}
```

Keep the signed terms unchanged. On delivery, change the same mission to completed and include `"progression_updates":[{"op":"mission","id":"berth"}]` in a complete turn proposal. For a sponsored Gate use the existing final-room clear and `[{"op":"gate"}]`. The fee is the remaining balance due. Leave the credit field untouched. The engine issues the standing, influence, adjusted fee and progression award together. Use the saved outcome to narrate the new balance, standing and any new offers. Failure or cancellation grants nothing. Only an established deliberate breach changes a mission from active to betrayed without a completion award.

| Risk | Mission standing | Influence | Betrayal |
| --- | ---: | ---: | ---: |
| routine | +5 | +10 | −20 |
| sensitive | +10 | +20 | −30 |
| critical | +15 | +30 | −40 |

A Gate earns 2 standing at E or D, 3 at C or B, 4 at A and 5 at S or EX. It earns twice this amount in influence. A declared opponent loses 2 standing on delivery or gains 3 on betrayal. Standing stays between −100 and +100. Secret relationships do not change automatically.

| Minimum standing | Access | Fee modifier |
| ---: | --- | ---: |
| −100 | Hostile | −20% |
| −29 | Rival | −10% |
| −9 | Neutral | 0% |
| 5 | Initiate | 0% |
| 15 | Member | +10% |
| 30 | Veteran | +20% |
| 55 | Elite | +30% |
| 80 | Master | +30% |

The pre-settlement tier determines payment. The next exchange uses the new tier. Positive percentages also reduce requisition prices. These thresholds, costs and effects are campaign balance defaults for 1.8.0. The separate Dispatch simulation keeps its own faction doctrines.

## Visit a desk

Set `context_pack.faction_offices` to a list of confirmed desk IDs such as `["WAYF"]` when the player reaches a staffed location. Clear or replace the list on departure. A request requires an established desk, the same location, a living player and a free turn. Put one of the following top-level fields into a complete proposal. Leave the character, inventory and mission list for the engine. Do not combine the exchange with another award.

```json
{"faction_exchange":{"op":"buy","faction":"WAYF","item":"Routefinder mantle"}}
```

```json
{"faction_exchange":{"op":"favor","faction":"WAYF","item":"Secure communicator"}}
```

```json
{"faction_exchange":{"op":"audience","faction":"WAYF"}}
```

A favor costs 20 IP and halves the discounted price, rounded up. An introduction costs 10 IP at Initiate access or higher. It opens a one-time pending request for that faction. The story must establish a reply and a meeting separately. Equipment goes into inventory. Use [loadout management](progression.md) to equip it. Each desk sells its [own Veteran item](../tools/faction_gear.py) for a base price of 2,000 credits. Inspect the desk before quoting a price.

Preview, review the final history event, commit once and reload the checkpoint. Keep proposals out of public narration. The host handles transactions. Linked Flutter can read the resulting ledger. A native narrative response alone cannot grant a purchase.

## Try the system

Open [The Ninth Berth](SGR-Ninth-Berth.html) in a browser with JavaScript enabled. The example starts with 450 credits and 10 standing at the chosen desk. It contains six contract branches and six follow-ups for each branch. Both decisions offer a write-in for the narrator. Restart and Back change only the exercise. No live campaign is loaded.

