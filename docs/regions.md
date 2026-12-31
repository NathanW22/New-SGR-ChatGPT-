# Local supply and relief

Try `python3 -B SGR.py region demo` in a complete game. The example creates and removes a separate practice save. A jammed lift interrupts freight. In the neutral example a utility belt costs 250, then 312, then 375 credits. The carrier can restore the route, or a player with a working kit can earn 240 credits at the critical stage. The exact invoice is computed by the same engine that settles it.

## At the table

Read `python3 -B SGR.py region` for the current desks, outstanding local notices, quotes and eligibility. If the list is empty there is no recorded desk. Never create one just to make a sale. Reading the board spends nothing.

A supply operation starts only when an established local office has a credible public warning and the player elects to read it. Preserve any active crisis, prior objective and deadlines. Do not interrupt a pending choice or load a save into an unrelated event. For example, at a confirmed WAYF desk draft `python3 -B SGR.py region post freight WAYF > notice.json`. Replace the desk with the actual ID from the local board. Preview and commit through [the normal protocol](action-director.md). A notice costs one committed turn and no minutes. Each exact location and category supports one incident under v1.

| Supply line | Affected inventory | Express prerequisite |
|---|---|---|
| freight | Repair kit, Engineering toolkit, Utility Belt | Repair kit |
| signal | Comlink, Secure communicator, Encrypted datapad | Comlink |
| safety | Padded Work Vest, Reinforced Work Gloves, Armored civilian clothing | Reinforced Work Gloves |
| shelter | Hooded Poncho, Insulated Coveralls, Thermal Scarf | Hooded Poncho |
| field | Ashwalker survival kit, Dust Goggles, Armored Dust Boots | Ashwalker survival kit |
| transit | Flight jacket, Spacer Jacket, Cargo Pants | Flight jacket |

The player can use the numbered options, a write-in, or request a later intervention at the same office. Commands such as `SGR.py region crew freight`, `SGR.py region express freight` or `SGR.py region wait freight` draft the operation. Respect the player's exact choice. Only a reviewed commit advances the clock.

| Minutes since warning | Faction response | Local surcharge | Crew base pay |
|---|---|---|---|
| 0–9 | Seeks local assistance | 0% | 120 |
| 10–39 | Rations stock | 25% | 200 |
| 40–69 | Sends a relief convoy | 50% | 320 |
| 70 onward | Restores supply | 0% | Closed |

Crew work takes 12 minutes. Express work takes five minutes, requires a serviceable tool and pays 75% before standing adjustments. The tool stays with its owner. A job must fit the time left. Pay is locked at acceptance. Success earns three standing subject to the cap and five influence. Existing faction bonuses and eligibility still apply. The engine uses whole credits and applies the surcharge before desk discounts. No one receives money for waiting. Ignore the problem and the clock still resolves it. A different port sees its own prices. The original receipt retains its local quote after the crisis ends.

Portable play resolves transactions. Linked Play receives the local public result through the factions view. The writer can use the consequences of a shortage without having to calculate it or solve it for the player.
