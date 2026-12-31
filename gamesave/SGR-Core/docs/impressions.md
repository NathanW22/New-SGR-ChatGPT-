# Who believes what · 1.20.0

## Play the return

After extraction run `python3 -B SGR.py impressions demo`. The exercise uses the real social resolver on a disposable graph. It spends no campaign time. A porter remembers a rescue on Day 4, Turn 25. By Day 190, Turn 4001, two different people have identified the same pilot in an act of brutality. Watch what happens when one identification is withdrawn. The graph decides when each account reaches the porter.

A possible scene at the lift, if the porter is actually present and the reports have arrived —

> The porter catches the closing gate with his boot, just as he did the day of the fire. Then he sees who’s inside. His foot comes away. “My brother still has the coat you wrapped him in.” He lets the mesh slide between you. “Tell me those two got the wrong man.”

The example grants no relative, location, dialogue or past action to a live save. In a real scene use only established relationships and details. Give a frightened ally room to help, doubt or leave. Keep the player's response open. A reputation cannot authorize an attack.

## Campaign host

Run the [encounter workflow](encounters.md) on genuine arrivals. Use `python3 -B SGR.py spotlight --host "action" NPC_ID` privately. The optional impression contains the current stance and the strongest relevant account, plus a newer development when different. A previous shared encounter allows the engine to mark whether this evidence is new since that meeting. Use `python3 -B SGR.py impressions --host NPC_ID` to inspect one listener. An empty result supplies no attribution. Keep these records out of player menus and shared narration.

Use the existing story or social decision and its outcome.social_updates. Only a confirmed firsthand observation warrants an account. Record one observation per actual witness of the same event under a stable case ID. Do not gather witnesses from location or cast alone. A broadcast requires an established choice to share. The engine picks reachable contacts, evaluates directed routes, respects contact limits and rechecks delivery. Keep share false for private observations. The existing report and later receipt operations also carry these memories. A retelling must use the received memory, never another account. Use the [betrayal operation](consequences.md) for betrayal. Do not charge a relationship twice.

```json
{"op":"account","id":"lift-medic","case":"lift-evacuation","deed":"brutality","identity":"recognized","witness":"medic","share":true}
```

- The ID is a unique social event ID. Use a case ID of 1–64 ASCII letters, digits, underscores, dots or hyphens starting with a letter or digit. Never encode a true name or an unresolved identity in a case.
- Deeds are rescue, mercy, brutality, intimidation or prowess. A claim concerns what the observer thinks happened. It cannot grant powers, resolve an investigation, alter faction standing or set alignment.
- Recognized means this witness identifies the PC. Suspected means uncertain. Masked provides no PC attribution. Excluded means a witness believes somebody else did it. Independent exclusions contest an identification. Never treat the claim as global truth.
- On a later turn, if the original witness actually withdraws the identification, add the following operation. It affects only that source. Share only with in-story justification. A disconnected listener retains the previous belief. Do not invent an acknowledgment.

```json
{"op":"retract","id":"lift-revision","origin":"lift-medic","witness":"medic","share":true}
```

For projections use `SGR.py effects draft.json NPC_ID` before prose. Preview the complete decision and commit only the authorized action. A changed checkpoint requires a fresh projection. Linked conversations read the same saved result. The campaign host owns new testimony and elapsed travel. A private disagreement belongs in flags[].

## Resolution contract

The owning ledger is social.events with social.reports. An account is its own origin, including through forwarded copies. Only a delivered receipt adds knowledge. Automatic sharing uses the existing two-hop limit and five campaign minutes per hop. Failed or pending routes do nothing. An automatic retraction follows previously reached routes. A source's own withdrawal removes that identification for listeners who receive it, including when the update arrives before a delayed copy. Other sources remain independent.

The resolver groups by listener, case and original witness. A distrusted sender cannot corroborate a report. Hearing the same root again cannot refresh its date or strengthen it. A recognized firsthand observation and a corroborated report are different bases. Both can cause fear of brutality. One credible report supports caution, while conflicting evidence invites investigation. No number of uncertain identifications proves recognition. Prowess alone can earn respect. An earlier rescue and evidence of power can color the same fearful return. An outstanding serious threat takes precedence over unrelated recent news.

social.impressions is a private, validated projection. Older snapshots without accounts need no new field. No backdated hearsay or retroactive score changes. Direct betrayal effects, relationship scores, commitments and contact boundaries continue under their existing owners. Host guidance has at most one focus and one later update per relevant person. Never attach the ledger to narration. The current release stops at an evidence-based response. Route planning, pursuit, interception and combat require separate decisions.

## Verification

Run `PYTHONPATH=tools python3 -B -m unittest test_impressions` and `flutter test test/impressions_test.dart`. The live matrix covers all 24 D-011 combinations. The same combinations are checked against Muse’s 24 independent fixture rows. A masked source may retract its own account without ever identifying the PC. Verify the unmodified checkpoint, restoration, duplicate roots, competing witnesses, failed corrections, forged deliveries, private contacts and the linked conversation.

