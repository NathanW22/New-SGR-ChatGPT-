# The scene brief · SGR 1.10.0

Use `/brief` in linked Play or a file-enabled campaign chat. Reading it consumes no time or resources. Keep the saved scene and its six suggestions plus the player's own input in place. The brief never writes a new objective, starts a thread, resolves an encounter or reveals a new identity.

From a trusted complete game extraction run

```sh
python3 -B SGR.py brief --text
python3 -B SGR.py brief
python3 -B SGR.py brief --host
```

The text view is for the player. The default JSON view pairs that text with structured evidence, the checkpoint and revision. Resume automatically includes the public brief. Linked Play passes the public projection to its narrator and offers the text view in /brief. The local host view includes active mission and simulation thread IDs for private cross-checks. Never send the host view to a provider, display it in a public menu or use a private ID as evidence. A linked Story Forge draft stores this view under private.sceneBrief when requested with --host.

## Reading the signals

- Look at resolveFirst before selecting a scene. If a fight, Gate or interruption is pending, use its owning resolver. A brief does not authorize a new turn.
- The public view shows active mission details, time estimates and open promises involving the player. An estimated departure window records what was reported. Without an observation timestamp it cannot count down. A meeting in the form `Day 2 03:00` gets a signed difference from the saved local clock. A negative value says the scheduled time passed. It does not establish attendance, a missed objective or a penalty.
- Keep observations, possession of evidence and unanswered questions separate. Only attribute a fact to another actor if the social ledger establishes how that actor learned it.
- Equipment checks cover common tracker deployment phrases and explicit requirements attached to saved choices. For example, add `"action_requirements":{"Open the service hatch":["Maintenance key"]}` to context_pack when establishing that requirement in a new scene. Keys must match the saved suggestion. Use carried item names. Omit stale entries when changing scenes. A listed item still needs an access and usability check. An unconfirmed item is a reason to verify, find a substitute or offer another route. Never grant it automatically. An unflagged action has no implied approval.
- Before committing, reload the current checkpoint. Rebuild the brief after any turn, inventory revision or change of host. Retain the original player text for a write-in.

## Ownership

The projection in lib/core/scene_brief.dart reads the verified folder snapshot. The portable dispatcher and linked Play use the same implementation. The existing campaign writer, world simulation and social ledger remain responsible for outcomes. Since 1.11.0 the [action director](action-director.md) ranks opportunities and checks candidates before display. Visible gear checks match the projected slots. The raw list stays on disk.
