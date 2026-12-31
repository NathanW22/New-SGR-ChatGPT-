# Intelligence and investigations · SGR 1.13.0

> Stamp: last reviewed against main 1.20.1+39 (25b30e7), 2026-12-30.

## First look

Use **/intel** in linked Play or `python3 -B SGR.py intel` in the extracted game. The read-only casebook under exports shows the same saved observations, open questions and custody statement alongside new case files. Existing observations remain as recorded. Preserve ambiguity when a source, time or owner was never established. A secured recording and the original objects discussed in it have separate chains of custody.

Open [The Hour Before Bidding](SGR-Casebook.html) for a short offline exercise. It compares two evidence routes through a Coronet dispute. Back and Restart affect only this example. The campaign keeps its full six suggestions and write-in.

## Narrator workflow

Check the current scene, local clock, active threats, deadlines, social obligations and known evidence before offering work. Avoid starting a side case during an unresolved departure, chase or urgent choice. Do not replace the player's existing assignment. A case creates a local situation with a new subject. Never substitute a known contact or infer guilt from an existing story thread. If an unnamed witness needs a full identity, use the NPC compiler with established occupation, location and knowledge locked first.

1. Use `python3 -B SGR.py intel --host` privately for the available themes. Six general themes cover cargo, relief, payroll, communications, debt and custody. Coronet adds lease and racing disputes. Kaelor adds prison intake. A local theme is preferred on a matching visit. An exact theme can be locked.
2. For a requested lead, use `python3 -B SGR.py investigate quay17 freight > action.json`. The seed is a short reusable word. This drafts a seventh-slot action, spends nothing and offers no proof. The same seed, place and theme reproduce the situation. Keep an accepted case's ID. Each theme opens once per saved location. Recording an opening or reopening uses one turn with no fixed time charge.
3. Inspect the draft privately. Run `python3 -B SGR.py preview action.json`. Only commit the exact authorized outcome with `python3 -B SGR.py commit action.json PREVIEW_ID`. Use the returned ID. Never show future outcomes or the hidden recipe as an observation.
4. Run `python3 -B SGR.py resume`. Present its six suggestions in order and the free seventh option. Use `python3 -B SGR.py choose 1 > next.json` for a selected number. A generated investigation action already contains its outcome and time charge. Preview and confirm it unchanged. Normal story options and original write-ins still need [the usual narrator review](action-director.md). A write-in matching an investigation choice keeps its checks. Do not manually patch a ledger to satisfy an unrelated write-in.
5. To return after another scene, use `python3 -B SGR.py investigate CASE_ID > return.json` at the original location. Reopening cannot resurrect a closed file. Interceptions, a pending action, combat, a Gate or death take priority. Keep past entries, turn costs and rewards on reload. Existing Story Forge cases can inform a scene, but their prose alone cannot issue a warrant.
6. Linked native Play shows the evidence and projected choices. Resolve mechanical investigation actions in the portable host, then reload Play. A live file and the static HTML snapshot can differ after play. Repack to refresh exports.

## Evaluating evidence

A playback has an identifiable source. Copying it adds no independent support. The player can sign out an original, then return it for a receipt. A certificate records authenticity of the object, not truth of its contents. Compare the independent trace with the original or with both a witness statement and playback. Reconcile the time discrepancy before reporting or referring. Disputes remain visible with a reference to the review. A refuted accusation ends without a warrant.

A signed referral moves held exhibits to the Accord registry. A returned original stays with the registrar. The reviewed ownership table drives referral, evaluation, warrant, tracking, a recorded surrender offer, live custody, remand and closure. Only a supported forgery in these generated files can reach a warrant. The scenario describes a voluntary surrender. Custody does not decide guilt. Political influence scores, gang simulation, autonomous pursuit and arrest of existing characters remain separate work. Completing one generated mission uses the standard side mission award once. No automatic bounty is paid.

## Development

Run `python3 -B skills/investigation_bank_1200.py --verify` and `python3 -B tools/casebook.py` to reproduce the bank and the public example. Keep the exact inputs and their stamps in the [catalog](SKILLS.md). The game saves the recipe, event sequence and discovered facts inside intelligence.json, governed by campaign_state.json. Existing saves with no cases require no new decisions. Future templates must preserve v1 semantics or migrate by version. Add coverage for contradictory claims, location locks, interrupted investigations and unseen outcomes before changing a rule.
