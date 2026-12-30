# The world between scenes

**SGR 1.14.0** · [Engine review](engine-review.md) · [Local supply](regions.md) · [Social decisions](actor-decisions.md) · [Story direction](story-direction.md)

The world advances on the campaign clock. The narrator writes from a local point of view. An interesting off-screen event earns its place in the story when someone has a way to learn about it or bears its consequences.

For 1.15.0 use the [new career rules](ambitions.md) for point spending, private goals and joint hiring. The measurements below describe the 1.14.0 baseline.

## What three generations of Crusader Kings teach us

These observations use published rules and developer explanations. The manuals describe player-visible outcomes. They cannot establish private implementation details. SGR has its own rules, code, pacing and setting.

| Source | Design finding | Decision for SGR |
|---|---|---|
| [Crusader Kings manual, loyalty](https://cdn1.macgamestore.com/data/manuals/Crusader_Kings_Manual.pdf#page=26) | As loyalty falls, new independent choices become possible. A relationship can affect eligibility before preferences decide the outcome. | Filter impossible jobs first. An otherwise ideal worker can refuse a payer with a sufficiently bad history. Compare only qualified local candidates. |
| [Crusader Kings II manual, intrigue](https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/203770/manuals/PDX7605US_CK%20II_Onlinemanual.pdf?t=1740566844) and [Way of Life](https://www.paradoxinteractive.com/games/crusader-kings-ii/add-ons/crusader-kings-ii-way-of-life) | A lasting focus gives ordinary activity direction. Ambitions give it a finish line. A plot can involve a different set of supporters from the people bound by office. | Profession sets a training track. A saved objective can shape the next exercise. Paid work leaves links between the actual participants. A project can finish while its owner's deeper ambition remains unresolved. |
| [Crusader Kings III developer diary 187, performance](https://store.steampowered.com/news/posts/?appgroupname=Crusader+Kings+III&appids=1158310&enddate=1761817834&feed=steam_community_announcements) | The developers describe reading a stable state before applying changes in order. They spread monthly work across days and reserve frequent updates for urgent activity. Reducing the largest spikes matters as well as average cost. | A chat turn can cover seconds or weeks. Use the previous snapshot, actual elapsed time and discrete deadlines. Count complete practice windows arithmetically. Keep one ordered commit. SGR still scans saved people and validates the full snapshot. No parallel scheduler is required for this version. |
| [Crusader Kings III developer diary 105, memories](https://store.steampowered.com/news/posts/?appids=1158310&enddate=1662468472&feed=steam_community_announcements) | Selected personal experiences can return later in interactions, especially when two people remember the same event. | Keep the evidence ledger. Select a few relevant memories at scene entry. Require co-witnesses for a shared moment. A secondhand report retains its source. |

## Run a turn in the portable game

1. Resume from the saved checkpoint. Read `python3 -B SGR.py story "player action"` for the public scene. This already filters contacts. The engine prioritizes proposed entrants, confirmed participants, names in the action, the current scene and objective, then current shared witnesses. A mention or scheduled shift alone proves neither attendance nor knowledge.
2. Before someone enters, use `python3 -B SGR.py spotlight --host "player action" actor_id other_id` locally with real saved IDs. Pass the likely entrant and the people they will interact with. Current confirmed cast is included within the six-person limit. For a crowd, inspect the relevant pairs separately. For a genuinely new character first compile a locked sheet, reconcile the backstory and register the NPC through the supported save workflow. Never clone an existing identity to fill a gap.
3. Use public anchors, history and known links for what the player already knows. Keep hostOnly local. It adds the selected people's goals, voice, routine, reactions, commitments, private pursuits, memories, completed jobs between them and up to three shared moments. Use `SGR.py actors --host actor_id` for a deeper check of one person's constraints. Respect unavailable and unidentified results. Never send private notes to a remote narrator or present them as public facts.
4. Decide what changes the immediate exchange. A courier might ask a former employer for advance payment. A guard who heard a rumor might double-check a name. Either can say nothing. Show a tell only when the character has a reason. Never turn an inference into a confession, or a private accolade into public fame.
5. In a reviewed outcome set `scene.scene_cast` to the distinct saved NPC IDs whose presence is established. It expires next turn unless reaffirmed. Record actual observations separately. Presence alone supplies no witness receipt. Preview, commit once, verify and refresh the scene against the new checkpoint. Keep six suggested actions and a write-in. Opening menus, reading a brief, loading a save and replaying a receipt earn no progress.

### Example of a return

A pilot takes a funded commission from a broker while the player is away. The pilot gets paid once. Later the pilot and broker approach the same counter. The local host can see the completed job between them. If the player missed it, keep that information private. A possible line is *“Same terms?” the pilot asks. The broker slides the chit back across the counter. “Read the second line.”* Their familiarity gives the player something to investigate without revealing what they arranged. Only commit the encounter that actually happens.

## Progress and limits

The portable world resolver tracks eligible saved NPCs in world_sim.journeys. It requires an active, available, identified, noncanonical character outside the Gate and a usable level. Foreground participants and assigned crew cannot simultaneously earn background practice. A matching assignments, training or practice block must last at least an hour. Count only full eligible windows, at most one per game day. A paid completion in that window replaces practice. No retroactive credit for unknown history.

Three practice windows finish a project worth 250 XP. Each distinct verified paid job is worth 500 XP. Progress uses the player level targets and banks earned advancement points. The first and fourth projects and first and third commissions unlock private distinctions. A practice search never finds a missing friend. An NPC cannot spend the player's money or settle a plot objective by training. The engine does not yet allocate earned points, plan multi-stage rivalries or simulate every person in the seed catalog. Native linked play reads the focused contacts. The portable commit path owns this background simulation.

## Reproducible load trial

From gamesave/SGR-Core on a supported portable host run `python3 -B tools/population_trial.py`. It creates temporary saves, adds staggered pilots, commits 30 days in one jump and retrieves a two-person host scene. One development run produced the following measurements.

| Synthetic pilots | Finished projects | Pilots gaining levels | Commit | Scene read | Serialized scene |
|---:|---:|---:|---:|---:|---:|
| 20 | 200 | 20 | 0.016 s | 0.018 s | 2,205 bytes |
| 500 | 5,000 | 500 | 0.395 s | 0.264 s | 2,205 bytes |

This measures a simple workload and the serialized result, including its private notes. It does not establish a constant runtime, a model token count or performance under dense conflict. The growing read time is the signal to watch. Next test conflicting goals, scarce vacancies, interruptions and many witnesses over repeated short turns. Compare the worst turns with ordinary ones. Add a disposable index by actor, location and next deadline when those measurements justify it. Rebuild indexes from authoritative records and check results against full replay before enabling them. Keep the same scene contract throughout.
