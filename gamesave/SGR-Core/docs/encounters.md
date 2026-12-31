# SGR 1.19.0 • Coming back

The campaign host settles time, meetings and public incidents. Linked Play reads the local cues and meeting window from the same brief. Mechanical responses use the campaign host. No migration invents visits, incidents, XP, missed obligations or prior conversations.

## Before a returning NPC speaks

Read the authoritative save. Use `python3 -B SGR.py spotlight --host "player action" NPC_ID` privately before entry and after preview. Keep actual speakers and companions in the scene. Register a new actor first. A physically present NPC must be active, available and at the current location when their location is known. A name in a report, a portrait, a remote caller and a scheduled shift never establish physical presence.

For an ordinary reviewed scene supply the following fields inside the outcome's scene, alongside the prose, objective and choices. Replace the sample with established IDs.

```json
{"scene_cast":["dispatcher"],"scene_spoke":["dispatcher"]}
```

Include everyone confirmed present on each continuing scene. List actual direct exchanges with the PC under scene_spoke. A silent observer only belongs in scene_cast. An empty cast or an omitted cast ends confirmed presence. A new arrival enters at the end of the elapsed interval. An actor already in the scene stays occupied through the interval by default. If they leave at its start, supply `"world_updates":{"leave_at_start":["dispatcher"]}` on the reviewed action. Do not use this to free assigned crew. Split a turn at a known intermediate departure.

The encounter index lives in world_sim.encounters under the stable actor ID. It records the first encounter, latest entry and presence, previous shared scene and last confirmed direct exchange with day, turn, time, location and action ID. A return snapshots changes to earned XP, completed practice projects, paid job count and new career accolades. Continuous scenes retain this comparison. Unknown past encounters remain unknown. Private totals are characterization material. They establish neither public knowledge nor a promotion, shared secret or reason to attack.

A timed appointment remains open at its exact minute. Crossing it records one elapsed window per mission and due time. Neither attendance nor failure follows from the clock alone. Review the actual evidence before changing the mission. Old dates before the simulation began receive no fabricated result.

## Public incidents

Try the following isolated exercises after extracting the complete game.

```sh
python3 -B SGR.py events demo freight
python3 -B SGR.py events demo alley
python3 -B SGR.py events demo market
python3 -B SGR.py events demo transit
```

Each compares a timely response with leaving the situation alone. The exercise uses a temporary campaign. The main campaign does not advance.

For live play the host may identify a suitable public setting on an ordinary action by adding, for example, `"world_updates":{"incidents":["freight"]}` to its outcome. Use the established scene and existing situation to decide whether to seed an opportunity. Use freight for a contested cargo lift, alley for a courier robbery, transit for a tram emergency or market for an apprentice race. Never schedule a tram without a platform, invent faction orders or insert a conflict into a quiet private room. Leave this field out on ordinary uneventful visits. Never require the player to ask for an event. An unresolved Gate, combat or pending decision takes priority. Only one opportunity can start at a site per game day and only after the last has closed.

The engine selects a matching row and warning offset from the site, actor and campaign day. It pins the row and advances the incident on committed campaign time even while the player is away. Suspending play spends nothing. Signs can precede an active window and the trace lasts for a limited time afterward. Only current cues at the exact site enter the scene brief. Do not read future text or off-site outcomes to the player. Work a visible cue into the current scene without forcing participation or abandoning the previous objective. Keep six contextual options and the write-in.

```sh
python3 -B SGR.py events
python3 -B SGR.py events HANDLE > response.json
python3 -B SGR.py preview response.json
python3 -B SGR.py commit response.json PREVIEW_ID
```

Use the handle only when offered and only for the exact response chosen by the player. A priced duration must fit within the active window. The commit checks the current offer, checkpoint, tools and remaining time. Read resume and brief again afterward. Never print internal handles to the player. A different choice uses its own resolver, and passing by requires no special refusal. The first four incidents settle their local outcome only. There is no automatic combat, payment, faction change, public rumor or hidden reward. Cross-street exposure, autonomous pursuit and multi-side battle resolution are future work.

## Distribution

The complete ZIP stores one copy of each unique workshop payload. The first launch verifies owners and restores missing duplicate paths in a writable extraction directory. Run `python3 -B SGR.py verify` before development or access to the full archive. No network or external library is needed to reconstruct these paths. Existing altered files fail verification. The updater accepts the compact format through its matching version and reconstructs the full core in staging. Original fully populated archive layout remains supported. Older games retain their own matching launchers. Never mix updater versions or override a downgrade refusal.

The complete manifest indexes logical paths. CONTENTS.json lists files physically distributed. The two sets intentionally differ. Physical count and size limits and the separate installed expansion guard live in tools/workshop_archive.py. Every prior revision retains its source, stamp, dependencies and output. Use tools/skill_index.py on the restored tree to verify.

