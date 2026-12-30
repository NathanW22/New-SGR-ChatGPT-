# Engine first, story second

The saved checkpoint owns the world. Read the player's actual choice, request its effects, write the scene, preview the complete decision, then commit only the authorized outcome. Re-read after every commit or interruption. Never carry a cached reaction across a checkpoint change. Menus and drafts do not advance the simulation. The current engine processes elapsed game time during turns, including long jumps. Real time between chats does nothing.

## A betrayal in portable play

Establish that the act happened, which NPC was harmed and who actually perceived it. An idea, bluff, suspicion or failed check cannot establish a betrayal. Resolve any prerequisites with the responsible host first. NPC identities come from the save. Never infer witnesses from friendship, occupation, an NPC schedule or proximity alone. The witnessed text must contain only information those witnesses could perceive.

For a reviewed story or social choice, use the following form privately. Replace placeholders with the selected action and confirmed actors. Pass arbitrary player text as a single literal argument via a subprocess argument list.

```sh
python3 -B SGR.py choose 7 "Sell the courier's route." > intent.json
python3 -B SGR.py betrayal intent.json courier "The pilot sold the route." courier clerk > draft.json
python3 -B SGR.py effects draft.json courier
```

The first ID is the harmed party. IDs after the account are the complete list of NPCs who saw the act, including the harmed party only if aware. Omit all trailing IDs for a secret act. The engine adds the PC. Never supply contacts, derived reactions, score changes, rumor recipients or deliveries. The command creates an editable decision draft with one social operation. The example uses fictional IDs. Do not paste it into an unrelated game.

For an ordinary story or social choice, `effects intent.json` also works without a betrayal draft. This uses the real transaction on a detached copy before prose exists. Its clock and direct reactions are projected results. The optional final NPC ID adds only that person's recent account and stance. Keep this view private. A reaction guides characterization without prescribing dialogue. A bystander cannot quote what someone else heard. Give the writer only the perspective needed for the current speaker.

Add the normal scene to draft.json under outcome, retaining the social operation. Follow [decision review](action-director.md) with that file, including a fresh preview and exact preview ID. Use full preview for combinations involving additional systems. If a result changes, revise the affected passage and preview again. The committed checkpoint takes precedence over any draft. Privately use `python3 -B SGR.py story "player action" ACTOR_ID` for later scenes or `actors --host ACTOR_ID` to inspect deeper history. A later truce retires earlier betrayal prompts without erasing the ledger.

## What the simulation owns

- The affected NPC and firsthand witnesses receive separate, directional reactions. The engine uses the existing ally links to distinguish protective witnesses. It clamps known relationship scores, adjusts reliability and records the direct subject's new goal. Missing base scores remain unknown. The subject rule follows the PC_BETRAYED_ME row in the state proposal.
- Each actual witness can send a claim on established outgoing NPC links. A recipient needs an available channel. A sent claim alone changes no recipient. At delivery the engine rechecks actors, identities, route and contact boundaries. A failed path stops. One pending route per recipient and incident prevents loops and stacking. Direct witnesses take priority.
- The starting tuning allows five game minutes per hop and two hops. A long turn can cross both. A distrusted sender produces a disputed memory without a penalty or onward spread. Later reports count less than direct knowledge. Only shared encounters affect the publicly displayed Contacts scores. A rumor can affect an NPC privately.
- The ledger records the cause, sender, receipt, exposure and response. A repeated commit spends nothing again. New turns recompute from saved state. No invented contact edges, automatic galaxy-wide faction penalty, scheduled omniscience or retroactive changes to old scenes.
- Use this resolver for confirmed PC betrayal in a clocked folder campaign. Native linked Play reads the resulting save and shared history. Use the portable host to adjudicate and advance time. Other relationship events retain their current resolvers. A concealed incident has no automatic discovery timer. Handle later discoveries as new verified information.

## Extending the engine

For each new event family define the smallest verified facts, eligibility and visibility, the owner of each calculation, timing, conflict priority, a deduplication key and a per-person narrative projection. Use the same resolver for preview and commit. Test secrecy, failed routes, long time jumps, stale snapshots, save reload and repeat delivery. Keep the narrator free to decide how the result sounds.
