# Context diet — Batch A (engine-dependence)

> Batch 3: salvage, echo-drop and policy composition now live in the
> single [narrator contract](narrator-contract.md). This doc remains the
> measured-anatomy and selection record.

Nathan's goal (2026-12-30): take work off the narrator AI's plate and make
it engine-dependent, saving tokens and giving the AI headroom to craft
immersive, engaging stories. This is Batch A of three: items #1, #3, #4,
#12 and #17 from the engine-dependence scan. Machine-readable contract:
`test/fixtures/context_diet.json`, checked by `tools/cross_reference.py`.
SGR 1.13.0 implements local roster selection, hides unlisted opening destinations, prunes faction suggestions, limits sandbox generation follow-ups to the delta, and compresses sandbox history. Opening tuples omit hidden and unplaced actors. The engine still holds all names for duplicate detection. Folder limits, policy consolidation and parser salvage are pending. The figures below are design estimates. Roadmap home is 1.17 PARITY
(`lib/play.dart`, `lib/core/campaign_play.dart`); the salvage and policy
parts are safe to land earlier because they change no save format.

## Re-verification against current main

Measured 2026-12-30 on main `99a83ada` (1.12.1+29), not the scan's 1.10
clone. `lib/play.dart`, `lib/core/generation.dart`,
`lib/core/campaign_play.dart` and `lib/narrator.dart` are byte-identical
to the 1.12.0 clone; `lib/core/narrative_context.dart` changed only in
Aegis Accord / Corellia cards. The seed grew: **211 NPCs and 34
locations** (scan: 165/33), 27 civic polities, 24 faction cards, 34
location cards. So the catalogue dump is worse than scanned, not better.

## Measured anatomy (chars; tokens ≈ chars/4)

Sandbox narrator call, mature campaign, typical location LOC023:

| Component | Before | After |
|---|---:|---:|
| Policy (narrative + request) | 4,710 | 4,594 (core+sandbox+generation, incl. engine-computes rule) |
| Narrator cards | 1,554 | 1,554 (unchanged; #13 is Batch C) |
| npcDirectory (211 seed rows 80,369 + routines est. 31,600 at 150/NPC) | ~112,019 | 5,002 (13 local full rows) |
| locations (all 34) | 15,955 | 1,977 (current + public index) |
| publicInstitutions (all 27, est.) | ~6,832 | ~253 (current only) |
| generatorOptions | ~3,500 | pruned, first call only (see #3) |
| committedHistory (cap) + previousScene duplicate | 24,000 + ~2,000 | ~7,110 (3 verbatim + 21 ledger lines) |
| profile / localNpcs / localGates / action (est.) | ~1,800 | ~1,800 |
| **Total** | **~172,370 chars ≈ 43,100.0 tok** | **~22,290 chars ≈ 5,572 tok** |

Hub worst case LOC001 (20 residents, 13 resident factions): after
≈26,500 chars ≈ 6,600 tok. Both beat the ~7,500 tok target. A generation
(spawn) turn today re-sends nearly the whole context on the second call
(~79k tok for the turn); with the delta envelope (#3) the second call is
~11k chars, so a spawn turn is ~8,200 tok total. Folder path policy
grows slightly (1,990 → core+folder) because the shared core carries
agency/canon rules the folder policy lacked; folder context shrinks by
the dedupe/caps in #4.

Two findings the scan missed, fixed by this batch:

- **Private routine fields go to the provider.** `Timeline.brief` /
  `Life.brief` include `privateGoal` and `privateAspiration`, and
  `play.dart` serializes the whole directory. The slim directory drops
  private routine keys even for local rows.
- **Hidden locations are in the dump.** All 34 location rows, including
  the four narrator-only sites, are sent every turn and offered on the
  opening call. The public index excludes them; they are never routing.

## #1 Slim sandbox context: local-full, remote omitted

Selection rule (fixture `selection`, golden examples LOC001/LOC023/LOC034
recomputed from seed by the validator):

- Full rows only for seed NPCs resident at the current location, plus up
  to 6 NPCs named in the verbatim history who are not resident. Row keys:
  `npc_id, name, species, role, faction_id, dialogue_voice, key_traits,
  routine` (`loc_id` dropped as redundant). Routine keeps only
  `where/activity/onDuty`.
- Remote seed NPCs are **omitted**, not stubbed. Travel is mechanically
  blocked and continuity stamps the location, so a remote NPC cannot
  enter the scene; duplicate-name protection already lives engine-side
  in `GenerationBatch.compile` (`knownNames`). Stubs for all 211 would
  still cost ~14,100 chars (~3,500 tok) as objects, ~8k as tuples, for
  no scene function. **Nathan decision:** omitted (recommended, hits
  target) vs tuple stubs (+~2,000 tok/call, AI can name-drop remote
  canon accurately).
- Opening call (no location yet): tuple stubs
  `[npc_id, name, loc_id, faction_id]` for all seed NPCs (measured in
  fixture) plus the public location index, so the AI chooses a public
  location without inventing canon duplicates. The generation delta then
  carries that location's full residents. If the AI returns an opening
  scene directly, residents are stub-known for one scene and full from
  the next turn.
- Locations: current row full + `id/name/type` index of the 30 public
  locations. Institutions: only the current polity, omitted when none.

Wiring (ChatGPT): `play.dart` context assembly — build the directory
from `scene?['locationId']` instead of all seed rows; `ports` map reduced
to the current key. `_sceneFactions` in `generation.dart` currently scans
`npcDirectory` for residents; feed it the local-full list (same result).

## #3 Generation round → delta envelope

Second call sends only fixture `delta_envelope.keys`: day/turn,
stamped locationId, playerAction, previous-scene stub (objective +
600-char prose tail), local full NPCs, and `batch.publicView`
(newNpcs/repairCandidates/newGate), localGates. Forbidden keys are
listed in the fixture; the validator checks the lists are disjoint.
`generatorOptions` is pruned on the first call: factions limited to
resident factions + gate-site locals + profile faction, classes for
those factions only; species/stages stay whole (small); sites already
current-only. Opening call keeps all factions (no location chosen yet).

Wiring (ChatGPT): `generation.dart` second `narrator.generate` call and
`options(location)` faction filtering. `GenerationBatch.compile`
validation is unchanged except the locationId echo rule in #12.

## #4 Ledger history compression

Last **3** committed scenes verbatim — the newest is the previous scene,
so `previousScene` is dropped as a duplicate — plus one engine ledger
line per older turn, newest 21, ≤160 chars, fields
`day/turn/action/objective/outcome`, built from committed records only
(the `/brief` projection is the model). Ledger lines never carry private
motives, unobserved facts, hidden location names, or player speech the
player did not write. **Nathan decision:** 3 verbatim (recommended) vs 2
(−~400 tok, thinner voice continuity).

Folder path: drop top-level `observations`/`custody` from
`narratorContext` (already inside `decisionBrief` — verified in
`scene_brief.dart`), cap brief observations to the newest 12, cap
contacts to 12 ordered promised-first then most recent shared evidence.

Wiring (ChatGPT): `store.dart narrativeHistory` projection (or a new
projection beside `recentNarrativeHistory` in `narrative_context.dart`),
`play.dart` context keys, `campaign_play.dart narratorContext` caps.
The durable event ledger is not truncated; only the projection changes.

## #12 Lenient parse, salvage, drop echoes

The engine stamps `locationId`; the AI never returns it (an echoed value
is ignored, never treated as travel). `objective` becomes optional:
absent keeps the current objective, present must be non-empty and
≤160 chars — so the AI still proposes objective changes but stops
echoing it unchanged every turn. **Nathan decision:** optional-objective
(recommended) vs engine-owned objective entirely (AI loses the ability
to advance the displayed objective in sandbox/folder prose turns).

Salvage order, before any re-call: strip markdown fences and preamble,
take the outermost JSON object, one trailing-comma repair pass, ignore
unknown keys, dedupe choices case-insensitively, trim/cap choices at
160 chars, keep the first six distinct, pad to six from the fixture
`choice_pad_pool` in order. Only missing/empty prose rejects;
`requiresResolution` passes through untouched. Generation requests:
locationId echo ignored except on the opening call, where it selects a
public location (hidden IDs reject). Sixteen malformed-input cases with
expected outcomes are in fixture `salvage.cases`.

Wiring (ChatGPT): `Opening.parse` in `narrator.dart` (stamp location,
optional objective, salvage), `continueCampaign` key check (unknown keys
ignored, not fatal), `generateScene` request-envelope check. Provider
structured output, where available, is transport work in `Narrator`.

## #17 Policy unification + cache-friendly ordering

One static core (agency, canon, knowledge limits, no-mechanics) plus a
per-path delta: sandbox, folder, generation. Fixture `policy` carries
the exact texts and char counts: core 1,725; sandbox 811; folder 1,147;
generation 2,058. Sandbox first call 4,710 → 4,594 chars; the bigger win
is one maintained rule set and an identical static prefix. Ordering:
core, path delta, narrator cards, then context JSON static-to-dynamic
(location index, local NPCs, current location/institution, ledger,
verbatim scenes, profile/local state, `playerAction` last). Anthropic:
`cache_control` on the core+delta system block; OpenAI-compatible
endpoints cache the identical prefix automatically. Do not strip a rule
the engine does not yet enforce until salvage (#12) lands in the same
change — today a format slip is a full-price re-call.

Wiring (ChatGPT): policy constants move beside `narrativePolicy`;
`Narrator.generate` gains the optional cache marker for Anthropic.


## Engine computes every derivative (Nathan, 2026-12-30)

> All calculations, formulas, for derivative need to be handled by the
> engine and the AI use the results.

The unified core policy now states this verbatim in operational form:
the AI never calculates, derives or estimates a number; it uses only
numbers and bands the brief or a result gives it; if a needed number is
absent it narrates around it or requests resolution
(`{"requiresResolution":true}` in the folder path), never invents it,
and never reverse-engineers hidden inputs (foe rating, check target,
odds, loot weights, market index, classification subscores) from a
band. Fixture `derived_results` is the contract: `brief_must_carry`
lists the derived totals every brief/results payload must include so
the narrator never has to derive them (vitality/Force current+max+band,
credits and last delta, level/XP/XP-to-next/AP, equipped effect
totals, check outcome + margin band, damage dealt/taken + foe
condition band, XP gained, faction tier + points away, deadline
countdown, travel minutes/fuel/cost, price paid, loot + rarity band;
disposition band and warrant class/bounty arrive with Batch C / the
Aegis Accord fixture and are cross-referenced, not duplicated here).
`withheld_inputs` lists what stays engine-side. The generation delta
envelope gains a `derivedResults` key carrying exactly those results
into the second call. Ledger outcome numbers are copied verbatim from
the settling receipt, never recomputed or totalled. No prompt
template, choice pad or policy delta may ask the AI for a computed
value (`forbidden_template_asks`, validator-checked). The full
formula inventory — every domain, current owner, evidence path and
result-only contract — lives in Batch B (`docs/engine-inputs.md`,
fixture `formula_inventory`); this batch owns the narrator-facing
rule and the brief/results carriage.

## Acceptance checks for the wiring PR

- Golden selection: directory for LOC001/LOC023/LOC034 matches fixture
  `full_npc_ids` exactly; no remote row, no `privateGoal`/
  `privateAspiration`, no hidden location in any payload.
- Delta: second-call payload keys ⊆ fixture allowlist; spawn turn still
  compiles NPCs, repairs and Gates; repair evidence quotes still found
  in verbatim history.
- Salvage: all 16 fixture cases produce their expected outcome; a fenced
  scene no longer costs a re-call; echoed wrong locationId cannot move
  the player.
- Continuity: objective persists when absent; history projection keeps
  the newest scene verbatim and drops `previousScene`.
- Engine-computes: core policy carries the rule; brief/delta payloads carry `derived_results.brief_must_carry` and none of `withheld_inputs`; no template asks the AI for a computed value.
- Validator and drift check stay at 0 errors, 0 waivers; Dispatch
  closure sources (`generation.dart`, `narrative_context.dart` are in
  the closure) mean a Dispatch rebuild + fingerprint refresh before
  merge, per the usual rule.

## Decisions for Nathan

1. Remote NPCs omitted (recommended) vs tuple stubs every call.
2. History verbatim count: 3 (recommended) vs 2.
3. Objective optional-from-AI (recommended) vs fully engine-owned.
4. Choice pad pool wording (fixture `choice_pad_pool`) — generic
   scaffolds only; domain pools are Batch B item #5.
