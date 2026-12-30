# Advancement and combat in linked campaigns

Play [Dock 12](SGR-Field-Trial.html) to try two loadouts in a three-round training encounter. The Python builder runs each path through the same resolver used for linked campaigns. Six moves are available per decision. The seventh prepares a custom action for an SGR narrator. A victory demonstrates the level 5 crate and lets you sample four one-point improvements. Nothing in this exercise changes a campaign.

## Checkpoints and player choice

The verified folder snapshot owns records.progression. The updater builds progression.json as a replaceable projection and checks it again on installation. Existing level, XP toward the next level and ap_pool values on a legacy character are the opening balance. Missing values start at 1, 0 and 0. The progression ledger owns subsequent changes. Old story decisions, stats, health, Force and possessions stay intact. No old events pay retroactive rewards. The separate Dispatch and SQLite systems retain their own balances.

Use `python3 tools/campaign_handoff.py --save gamesave resume` for the public checkpoint. Use `python3 tools/loadout.py --save gamesave --html loadout.html` to prepare a local planner. Its proposed changes are bound to the checkpoint. Old proposals cannot apply on another branch. Read-only browsing, previews and exports spend nothing.

### Management

The player controls every spend, skill selection, crate opening and gear change. Leaving something unclaimed banks it automatically. Use the exported proposal, or construct one with the actual revision, a new action ID and only explicitly chosen operations.

```json
{
  "action_id": "fit-kit-01",
  "expected_revision": 0,
  "management": [
    {"op":"equip","slot":"utility1","item":"Repair kit"}
  ]
}
```

Preview the exact proposal first. Check the projected gear, resources and last_management messages. After a confirmed decision, run commit with that same file and verify the resulting checkpoint. Never interpret comments, menu visits or draft generation as an instruction to commit.

```sh
python3 tools/campaign_save.py --save gamesave preview --proposal proposal.json
python3 tools/campaign_save.py --save gamesave commit --proposal proposal.json
python3 tools/campaign_handoff.py --save gamesave resume
```

A successful management transaction advances the save revision only. All operations succeed or the original save stays intact. The story clock, scheduled jobs, promises, action suggestions and scene history remain fixed. A replay of the identical proposal is idempotent. A staged UI edit, pending action, current Gate or active duel blocks management.

| Operation | Required fields | Behavior |
| --- | --- | --- |
| spend | stat, amount | One AP per point, cap 100. Endurance and Force sensitivity raise the corresponding maximum without refilling it. Narrate the saved physical beat. |
| equip | slot, item | Exact owned item name. Replacing gear returns the old item to carried status. |
| stow | slot | Removes the equipped bonus and retains ownership. |
| open | level | Opens that earned crate once. Items enter inventory unequipped. |
| skill | level, name | Select one available passive talent at that milestone. |

Slots are head, chest, legs, feet, main, off, back, neck, ring1–2 and utility1–3. A legacy body slot maps to chest. Inventory membership alone grants no bonus. Only registered working items in compatible slots count. Unknown items and evidence remain carried. The same named item cannot stack across multiple slots. Changes to equipped gear feed the living portrait record. Refresh the planner after a commit.

## Gameplay awards

Include a top-level `progression_updates` list in an otherwise complete gameplay proposal. The host checks the fiction and the actual objective first. Use stable IDs across retries, alternate approaches and chats. Never change an objective ID to repeat an award. Omit the list for no mechanical result. The game rejects arbitrary XP or AP grants. Inspect the preview before writing final narration and six grounded suggestions with a separate write-in. Keep the same mechanical inputs if adjusting the text. Re-preview, commit once, verify, then render. The newest history event contains a public resolution summary. Hide internal ratings and raw rolls.

| Source | Example operation | Requirement |
| --- | --- | --- |
| Side mission | `{"op":"mission","id":"lift"}` | One existing active mission changes to completed in this turn. Previously recorded main and faction mission kinds pay 3,000 and 1,500 XP. Other missions pay 750. |
| Gate | `{"op":"gate"}` | The same active final-room Gate changes to inactive and cleared. E, D, C, B, A, S and EX pay 350, 850, 1,700, 3,500, 7,500, 15,000 and 25,000 XP. |
| Check | `{"op":"check","domain":"engineering","difficulty":"challenging","objective":"lift-interlock"}` | One meaningful, host-verified objective. Social, engineering, duel and Force checks use the underlying attribute pair, perk bonus and equipped effects. Targets 40, 75 and 110 pay 250, 750 and 2,000 XP on success. A Force attempt costs 10 even on failure. |
| Combat | See below | Only an actual defeat grants XP. A retreat preserves the opponent's remaining health. |

A check or combat round must come first and may occur only once in a turn. Leave the PC and inventory unchanged in the input. The resolver applies those costs. An unsuccessful check or unfinished fight cannot also award a mission. Only stack independently earned completions. The host is responsible for evaluating objective identity, difficulty and mission context. Do not double-count one achievement as two rewards.

The first threshold is 1,000 XP. Each following threshold is 20% higher, rounded to the nearest whole number. Carry overflow through every level. At the level 50 cap, retain surplus XP without additional levels. Award 3 AP per level, replaced by 4 at multiples of five. Reaching 50 grants an additional 10 AP once. Completing 50 distinct Gates grants 5 AP once. Other faction, ship and companion milestones await those systems.

After a gain, show XP earned, level changes and available AP. At every fifth level offer a sealed crate of two to five items, themed to the character and seeded by identity and level. At every tenth level offer one unlearned skill. Present the player with immediate and deferred options. Never auto-spend AP or silently equip a reward.

## An opposed round

The host must establish a local, active opponent in a prior scene, with a stable ID and a private opposition profile. Assign plausible values for the role and setting. The following example is a training sentry.

```json
{"location":"Dock 12","rating":62,"vitality":50,"attack":19,"range":"far"}
```

Use the matching ID and one declared option in each slot. Leave the NPC records unchanged in this input. Never auto-select a player reaction. Ask for any missing decision when it affects the outcome.

```json
{"op":"combat","foe":"lock-12","action":"saber","bonus":"aim","move":"close","reaction":"parry"}
```

- Actions include saber, blast, force, strike, guard and escape. Saber and strike require close range. Blast requires a blaster. Force costs 10. Escape requires far range.
- Movement is hold, close, withdraw or cover. Bonus is aim, evade or none. Reaction is parry with a saber, dodge or none.
- Perception plus agility determines initiative against twice the opponent rating. Ratings are a local proxy for this version. Preserve the opponent's profile for re-entry. Rolls are keyed to the player, opponent and round. Editing prose or retrying never rerolls them.
- Armor, cover, evasion and reactions reduce damage. A faster opponent can interrupt the action. Zero player vitality ends the duel and marks the player dead. A defeated opponent is incapacitated. This does not establish a kill or authorize free loot.
- Defeat XP equals 250 plus five times the opponent rating, plus 50 times any positive gap over the player's mean combat aptitude and reflexes. Double the result against at least twice the player's rating, then cap at 10,000. This uses the core DeepSeek coefficient. Full galaxy rankings are deferred.
- Continue the same opponent until victory, defeat or escape. Linked native Play pauses ordinary narration and comms during a duel. It can read the new equipment, advancement and milestone records. The file-enabled campaign host handles mechanical decisions, inventory transactions and combat. Do not claim a menu or offline preview committed a result.

