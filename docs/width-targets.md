# Content contracts through 2.0.0

> Stamp: last reviewed against main 1.24.0+47 (57d63e5), 2026-12-31.

[Assignments](assignments.md) · [Roadmap](../ROADMAP.md) · [Protocol](length-width-protocol.md)

These are proposed coverage targets for Muse. Counts refer to the named fixture or pool. Count distinct validated keys only. An empty future fixture says nothing about existing unit tests. No change here authorizes a campaign event, tuning, new canon or a runtime read of a test file.

Submit each JSON file under `test/fixtures/` with `schema` equal to the exact contract name below, `source` set to the reviewed source path, `revision` the source commit, and `rows` a list. IDs are permanent, unique within the file and never recycled. Use UTF-8, pipe-separated tags where specified and exact case. Include an addition and a failing mutation for each validator in the same PR. Regenerate twice and compare bytes. Never send these tables to a narrator.

## pursuit.decisions.v1

D-013 · 1.21.0 · 18/18 engine combinations · 18/18 independent fixtures · `test/fixtures/pursuit_decisions.json` · source `tools/pursuits.py`. PD001–PD018. Full product of motive (verify, protect, oppose), evidence (suspected, corroborated, withdrawn) and route (open, blocked). Fields id, motive, evidence, route, allowed, forbidden. Synthetic tokens only. Never assume a successful attack, traversal without travel or a target's true identity. See the local resolver in 1.20.3 and the [D-015 duty tests](pursuits.md).

## pursuit.transit.v1

D-016 · 1.21.0 · 24/24 engine combinations in tools/test_transit.py, external fixture optional. Use test/fixtures/pursuit_transit.v1.json and tools/pursuits.py. Stable PT001–PT024. Cross three motives with open or blocked access, continuous or interrupted duty and active or corrected evidence. Fields id, motive, access, duty, evidence, expected. Use verify, protect, oppose and a single expected result of eligible, wait or abandon. A correction takes precedence, then access and duty. Eligibility never means arrival.

## impression.sources.v1

D-011 · 1.20.0 · 24/24 live tests · 24/24 independent fixtures · `test/fixtures/impression_sources.json` · source `tools/social.py`. IS001–IS024, full product of channel (witness, independent, echo, failed), identity (recognized, suspected, masked) and correction (unchanged, corrected). Row fields id, channel, identity, correction, origin, recipient, receipt, allowed, forbidden. Synthetic tokens only. A failed report supplies no knowledge. An echo keeps its origin. Masked identities stay protected. Accept corrections only with evidence of delivery.

## public_event.v1

D-012 · 1.21.0 · 32/32 live templates with 28 reviewed additions at `assets/public_events.json`. Stable PE plus three digits, unique. Each row carries site, warning, duration, trace, sign, active, aftermath, option, minutes, item and result. All times in positive integer campaign minutes. Use an existing gear name or null. Preserve PE001–PE004 and their site vocabulary. Reserve new site types for provisional fixtures. See [issue 43](https://github.com/NathanW22/New-SGR-ChatGPT-/issues/43) for the 58 remaining test combinations across entry, ambush and settlement. Name each fixture after its contract, with source `tools/public_events.py`.

## reunion.knowledge.v1

D-010 · 2.0.0 · 12/12 verified · `test/fixtures/reunion_knowledge.json` · source `tools/intel.py`. Assign RK001–RK012 in the order below with witness varying fastest. Provide a distinct synthetic subject token and a forbidden private marker per case. The subject knows only their own observation or the delivered report. The deadline alone grants no knowledge. The existence of a record does not imply the subject possesses it.

| Field | Allowed values |
|---|---|
| id | RK001 through RK012 |
| evidence | original, duplicate, testimony |
| deadline | ahead, elapsed |
| witness | present, uninformed |
| knowledge | witnessed for present, unknown for uninformed |
| subject | unique synthetic identifier |
| forbidden | nonempty array of private strings |

```json
{"id":"RK001","evidence":"original","deadline":"ahead","witness":"present","knowledge":"witnessed","subject":"synthetic-01","forbidden":["PRIVATE_RK001"]}
```

No report deliveries in this first matrix. Vary travel details only in accompanying notes. ChatGPT will exercise actual custody, travel and time against the agreed expected knowledge.

## rebuild.faults.v1

D-009 · 1.18.0 · 12/12 executed directly in `tools/test_recovery.py` · separate fixture optional · `test/fixtures/rebuild_faults.json` · source `tools/update_game.py`. Cross `missing_projection|stale_projection|writer_busy|corrupt_snapshot` with `preflight|staging|before_publish`. Use one enum value per column. In that order assign RF001 through RF012, boundary varying fastest. Required row keys are id, fault, boundary, outcome, turn_delta and preserve. Outcomes are `repair_copy` for a recoverable projection before final validation, otherwise `abort`. Never publish after a last-moment fault. Preserve the original throughout. Use integer zero and literal `ledger|actors|knowledge|ui`. No game files, real secrets or fault execution. Submit validation and mutation evidence alongside rows.

```json
{"id":"RF001","fault":"missing_projection","boundary":"preflight","outcome":"repair_copy","turn_delta":0,"preserve":"ledger|actors|knowledge|ui"}
```

## 1.17 accepted coverage

All 12 career rows, 20 portrait cases and 10 transfer cases are covered. The versioned runtime copy at `assets/career_exercises.json` matches its approved fixture. Refresh both together. Existing careers without exercise IDs retain the original plan. Historical intake specifications follow.

## career.exercises.v1

D-006 · `career_exercises.json`. The live owner is PATHS in `tools/ambitions.py`. Keep exact aim strings. Each row has `id` (EX plus three digits), `aim`, `steps` (three distinct ordered strings) and `tags` (the literal `practice|alternate`). Use preparation, constrained rehearsal and verification in that order. Keep steps independent of species, employer and location. Exclude XP, ranks, money awards and actual plot resolution. GENERAL and INCOME stay intact. Example of the row shape using the existing sequence, excluded from the new count:

```json
{"id":"EX000","aim":"Protect family","steps":["Map evacuation routes","Run a blackout drill","Rehearse a failed rendezvous"],"tags":"practice|alternate"}
```

Baseline 12 × 3 = 36 live steps. Add 12 rows for 36 proposed steps. In review verify the phase semantics and pin order against approved IDs. ChatGPT will keep in-progress plans on the original sequence and provide a legacy default before selection can consume alternates. A private agenda projection can contain `{"next":"Run a blackout drill","status":"in practice"}`. It grants no success and supplies no formula inputs.

## portrait.observation.v1

D-007 · `portrait_observations.json`. The live owners are appearance observation history and `tools/portrait_view.py` details. Cross Equipped, Injury, Cybernetic, Condition and Disguise with observed, unseen, unchanged and cleared. Each row has `id` (PV plus three digits), `category`, `event`, `before` and `after` (synthetic visual objects), `expected` (ordered display pairs), `revision` (keep or replace) and `forbidden` (nonempty list of private test markers). Place each marker in the concealed input. For an observed change include a hidden secondary item. Clear by healing, removal, unequipping or ending a condition or disguise as applicable. Preserve prior identity. Example:

```json
{"id":"PV001","category":"Equipped","event":"unseen","before":{"equipment":["Field coat"]},"after":{"equipment":["HIDDEN_KIT"]},"expected":[["Equipped","Field coat"]],"revision":"keep","forbidden":["HIDDEN_KIT"]}
```

Test the last observed state, never project the latest hidden state directly. A mask suppresses the kit. Check all 20 combinations in Python, Dart and offline projections once wired. The narrator may receive the visible coat only. No local paths, revisions or fingerprints in prose.

## transfer.parity.v1

D-008 · `transfer_parity.json`. The owners are `tools/campaign_handoff.py` and `lib/core/campaign_folder.dart`. Cross Intel, Galaxy, Missions, Ship and History with portable-to-linked and linked-to-portable. Fields are `id` (TP plus three digits), `view`, `direction`, `scenario` (resume, interrupted or retry), `preserve` (exact ordered tags below) and `forbidden` (private marker list). Cover every scenario at least once in each direction. Compare the synthetic starting checkpoint to the restored checkpoint after two imports. Include clock, resources, actors, known facts, six choices plus write-in and UI. An unsupported path stays open.

```json
{"id":"TP001","view":"Intel","direction":"portable-to-linked","scenario":"retry","preserve":"clock|resources|actors|knowledge|choices|ui","forbidden":["PRIVATE_SOURCE"]}
```

## Closeout

Muse reports valid rows over target, missing keys, mutation names and token impact. ChatGPT records live versus provisional counts separately, tests migrations, verifies Dispatch and checks the flags inbox. A confirmed flag needs a regression fixture with its ID. A repeated ID reopens the issue. Review all open notes at 1.19 close (next milestone close after this stamp), including any that missed their target. Nathan decides scope, tuning and canon.

## Trait framework · 1.20.2

[D-014 trait coverage](../skills/traits-121.md) · 72/72 cards, 12/12 backgrounds, 48/48 efficiencies and 36/36 evidence scenarios.

## reunion.evidence.v1

D-017 · 1.22.0 · 24/24 supplied cases (A-040). Use test/fixtures/reunion_evidence.v1.json and tools/spotlight.py. RE001–RE024. Cross journey (on_time, delayed, cancelled), presence (possible, confirmed), knowledge (private, disclosed) and prior_use (new, repeated). Fields id, journey, presence, knowledge, prior_use, allow_hint. Use a Boolean for allow_hint. A new, confirmed return from a completed trip permits one private hint. Only independent disclosure can make any detail public. A cancelled trip provides no arrival cue. Keep prose, names and route IDs out of the fixture.

## generator.compat.v1

D-018 · 1.23.0 · 30/30. IDs GC001–GC030, two cases per CLS-01 through CLS-15. Each row has id, class_id, faction (catalog key or null), legacy_name (exact string or null), scenario (legacy or conflict), result (match, unsupported or reject). Use nulls for an unsupported legacy match. Compare against the creation fixture and lib/core/npc_catalog.dart. Require zero secret fields, duplicate IDs or waivers. Keep fixtures provisional until the receiving code ships.

## native.layout.v1

D-019 · 18/18 tested rows in test/fixtures/native_layout.v1.json. IDs NL001–NL018. Cross device (phone, tablet, windows) with scenario (portrait, narrow, keyboard, large_text, resize, offline). Exact keys id, device, scenario, width, height, text_scale, panes. Positive logical integers for dimensions, numeric scale 1–2, panes 1 or 2. Example NL001 uses phone, portrait, 412, 915, 1, 1. Compare with [the native plan](native-clients.md). Guard against unknown fields, unsupported labels, repeated pairs, fractional dimensions and stale breakpoints. Keep these fixtures out of the live layout.

## device.exchange.v1

D-020 · 12/12 verified in test/fixtures/device_exchange.v1.json. Use schema device.exchange.v1 and rows with exactly id (DX001–DX012), direction (to_device or from_device), scenario and result. Cover fresh → accept, repeat → unchanged, stale → hold, diverged → hold, partial → reject and pending_edit → reject in each direction. No paths, tokens, personal data or embedded saves.

## linked.actions.v1

D-021 · 0/20 provisional cases in test/fixtures/linked_actions.v1.json. Source tools/decision.py and lib/core/campaign_folder.dart. Use LA001–LA020 with exactly id, domain, scenario, disposition. Cross equipment, contact, gate, public_event and reunion with preview → unchanged, commit → once, retry → replay, stale → reject. Validate the complete product, exact vocabulary and absence of hidden fields. No narrator inputs or formula parameters.
