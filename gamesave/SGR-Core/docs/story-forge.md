# Story Forge · 1.5.1

Use [the offline generator](SGR-Story-Forge.html) to workshop a scene. It runs the same Dart code as the host command. Select a value to lock it. The value below a Random selector cycles only that field. The eight controls are situation, pace, voice, motive, lead choice, explanation, sensory detail and cost. Export a clean player draft or a private plan. Keep all host files and generator requests private. The fixed cover is a concept study.

## Choose the smallest generator that helps

| Narrative need | Output | Host check |
| --- | --- | --- |
| Arrival or transition | Place, sensory cue, physical focus | Keep the actual location, time and access route |
| Someone has a reason to speak | Contact role, motive, voice, sample and knowledge limit | Reuse an existing person where possible |
| Player needs a direction | Mission, stake, opportunity and exit | Keep the current goal unless the player chooses another |
| A mystery needs support | Evidence, candidate explanation, two tests and custody | Seek independent support before revealing an answer |
| Delays might matter | Three pressure stages and a clock proposal | Show a warning before an irreversible change |
| A real choice is due | Six distinct attempts with risks and checks, plus a write-in | Adapt every option to equipment, positioning and time |
| An action resolves | Success, partial progress, setback and a return hook | Let mechanical results decide what actually occurs |
| Art would add meaning | Spoiler-safe visual focus and setting | Compose with approved asset skills and stamp the result |

## File-enabled host

From a trusted matching release with Dart dependencies installed, create request.json. This example lets the current location select its situation.

```json
{"seed":"dock-shift-7","locks":{"pace":"tight","voice":"guarded"},"reroll":{"detail":1}}
```

```sh
dart tools/story_forge.dart --options
dart tools/story_forge.dart --save SAVE --host < request.json > host.json
dart tools/story_forge.dart --save SAVE < request.json > player-draft.json
dart tools/story_forge.dart --save SAVE --npc < request.json > contact-request.json
dart tools/generate.dart --engine < contact-request.json > candidate.json
python3 tools/story_capture.py --save SAVE host.json
```

The tool reads a verified folder snapshot. Confirm the basis checkpoint, objective, committed history and existing threats before use. If a saved site is not recognized, lock a compatible case explicitly. The first six case families are port, frontier, court, ruins, underworld and Gate perimeter. The authored situations are starting points. Seeds vary the connected details. A location match alone never justifies inserting a new event into an ongoing decision. An active Gate belongs to the current room resolver. Pending actions must be resolved first.

The proposed contact is an optional unaffiliated local. Check the roster, current room and public knowledge before creating them. If a returning NPC fits, repair missing fields instead. Verify motives, lines and costs against their actual personality. Resolve duplicate IDs and room constraints before approval. No NPC, item, relationship, credit or mission is granted by a draft.

Adopt host.bridges.world_updates only when the story establishes the operation, actor and interval. Merge with other updates on a normal proposal, preview the turn and verify the result before committing. Leave the clock out when the player walks away from an unestablished lead. Give the custom action equal weight.

Use story_capture.py for a selected host plan before its checkpoint changes. It reruns the exact request, rejects edits and stale campaign plans, then archives the result as a private reusable skill. An offline draft remains a proposal. For a revised plan archive the actual edited source through the general recorder. Record only accepted story facts in the owning game records. The asset archive never supersedes the campaign.

## Pacing

Start from the last consequence. Offer one new detail the player can act on. Let a character want something even if the player ignores them. Reveal the cost through a visible change. If an attempt fails, preserve a route forward that costs time, trust, evidence or leverage. On return, show what changed and who remembers. Track which premises have been used and avoid repeating one just because a seed changed.
