# Living world · 1.5.0

Campaign hosts run the simulation inside the same transaction as the turn. A preview performs the same validation and calculations on a copy. No wall-clock time elapses while the game is closed. Use the active folder campaign, not the browser sandbox. Read the private ledger before writing prose.

1. Resolve the player's action and its time cost. Keep clock_state and context_pack aligned. Use consistent campaign time across locations. Skip menus, art and maintenance entirely.
2. Add world_updates to a normal turn proposal if the story creates a lasting opportunity or threat. For ongoing threads, elapsed campaign minutes drive the outcomes without a second instruction. Do not invent deadlines, actors or locations to satisfy a quota. Give major pressure a visible warning and a possible intervention.
3. Preview privately. Review completed jobs, faction stages, Gate phases and local rumors. Only disclose developments that reach the player through an observation, witness, communication or evidence. Include a thread ID in observe when that happens. Write the visible consequence into prose and choices. Keep hidden causes out of both.
4. Recheck the original proposal after narration. Commit once. Use the exact proposal, never the previewed snapshot as the new input. Resuming, rereading or retrying a committed action must not pay anyone twice. Check the new snapshot and render the decision with six options and a write-in.

```sh
python3 tools/campaign_save.py --save /path/gamesave preview --proposal turn.json
python3 tools/campaign_save.py --save /path/gamesave commit --proposal turn.json
python3 tools/campaign_handoff.py --save /path/gamesave resume
```

## Example fragment for a hypothetical port

Use existing IDs and exact location strings. Do not seed these examples in an unrelated campaign.

```json
{
  "world_updates": {
    "register": [
      {"kind":"job","id":"seal-4","payer":"dockmaster","location":"Port 4","interval":45,"activity":"work","trait":"Meticulous","pay":18,"outcome":"A fresh seal covers the broken inspection latch."},
      {"kind":"operation","id":"cordon-4","faction":"Harbor authority","location":"Port 4","interval":60,"stages":["A patrol arrives at the cargo stairs.","The public stairwell closes."]},
      {"kind":"rumor","id":"lost-list","source":"Port steward","location":"Port 4","route":["Market","Terminal"],"interval":30,"ttl":240,"claim":"Two manifests bear the same signature."},
      {"kind":"gate","id":"gate-7","rank":"B","location":"Old mine","interval":120}
    ]
  }
}
```

These threads start at the end of the registering turn. Existing clocks advance first. Interventions such as `{"world_updates":{"stop":["cordon-4"],"observe":["lost-list"]}}` take effect at the action's completion. A stop cannot undo an elapsed stage. Divide a long action into separate decisions when the player can reasonably interrupt it. IDs are permanent. Times and intervals are integer minutes. The host remains responsible for the plausibility of each opportunity, its dependencies and the time spent.

* **Shifts** use the NPC compiler's Schedule section, including overnight periods. An explicit world_schedule overrides it with a list of start, end and activity slots in minutes since midnight. Inactive NPCs have no shift. A shift alone establishes intent.
* **Jobs** settle once at the deadline. A living, local employer funds them from their NPC credits. Use a common locationId or location on the employer and workers. Only living noncanon civilians outside Gates, present before and after with matching shifts and a wallet, qualify. Set the worker's status appropriately or cancel if an interruption invalidates the job. Matching personality comes first, then earned employer trust and a stable ID tie-break. A worker can accept one assignment per minute. Payment conserves credits and completed work raises the employer's private professional trust by one, capped at ten. This is distinct from PC relationships. Unfilled and unfunded jobs have no successful outcome.
* **Operations** advance through authored milestones. Results remain in world_sim.events. Apply their physical or mission consequences through the owning records during the same turn. A public stage description may be revealed only when earned. Do not encode private strategy in public stage text.
* **Rumors** spread along a defined route and expire. They remain unverified even when widely heard. The original source is private. Earlier dated reports remain in the player's memory after expiry.
* **Gates** escalate from Flickering to Unstable, Critical and Breach imminent. Use the existing Gate ID and rank E through EX. Stop the clock on containment or closure. Only the Gate resolver can authorize an actual breach, damage, combat or rewards. Never regenerate residents.
* **Persistence** uses the private world_sim record and its JSON projection. Original 1.4 saves acquire the record during their next timed host commit. The preview schedule format is retained. Same-instant Flutter folder decisions preserve the ledger and can read the latest twelve observed reports through Intel. Travel and time-changing actions use the file-enabled host. SQLite and browser Dispatch keep their existing timelines.
