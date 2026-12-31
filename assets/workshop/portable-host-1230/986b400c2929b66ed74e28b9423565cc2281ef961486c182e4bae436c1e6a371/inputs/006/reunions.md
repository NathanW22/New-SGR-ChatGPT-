# Returning contacts · 1.22.0

The mechanic is a single opportunity to use a verified return. An NPC can arrive with their own agenda. The player still decides what happens.

## At the table

1. Run `python3 -B SGR.py pursuits --host` to find a possible encounter. An opening proves neither presence nor an intention to attack.
2. Commit only the participants actually seen in the scene. Supply `scene_cast` in the outcome. Supply `scene_spoke` only for an actual exchange.
3. Before writing the next beat, use `python3 -B SGR.py spotlight --host "Listen."`. For a returning actor, compare the previous shared day and turn to changes while away. Read the actor's current belief and the basis for it. A belief can be wrong. Check ties, obligations and what is visible before choosing a hook.
4. Use at most one suitable detail. A dispatcher who once trusted the player might hold the lift for everyone else, then wait for the doors to shut before asking about the reports. If the reports were retracted, let the correction matter. Leave the player's words and intentions open.
5. Keep private travel, proof, motives and unseen accomplishments off the public contact card. A corroborated report and a hostile motive still give no permission to attack. If an outcome conflicts with the scene, preserve the result and use `flags[]`.

## Contract

A pursuit records a private `reunion` only for a confirmed new entry at its original shared place. The saved entry action, day and turn bind the opportunity to that encounter. An arrival additionally requires a completed leg for the same person and pursuit, verified final stop and matching travel receipt. Delay on any matching leg survives. An unrelated trip never supplies a travel story. A local meeting may have an approach alone.

The portable spotlight and linked action director project the same resolved approach. For example `{"status":"met","approach":"verify","journey":"delayed en route"}`. A reported claim invites verification. Only firm evidence supports a stronger approach. The engine owns this decision. The narrator supplies no arithmetic. The report stays private even if a separate public fact exists.

The opportunity lasts for the entry turn. Reopening a menu, previewing the same action twice and declining to write dialogue leave that checkpoint intact. The next committed turn retires the cue even if nobody spoke. This is an opportunity window, never a simulated conversation or proof of disclosure. Reopening an older met pursuit without a verified receipt leaves the historical meeting intact and suppresses the travel cue. No invented backfill.

Keep at most six actors, two recent accolades per summary, two commitments and two relevant memories per actor. The complete ledger stays in the save. Use `python3 -B SGR.py transit demo` for a disposable comparison of a meeting, closure, correction and missed opening. Run `python3 -B -m unittest discover -s tools -p test_reunions.py` from the engine root for replay and privacy checks.
