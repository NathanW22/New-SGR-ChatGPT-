# Engine owns the inputs · Batch B contract

Nathan's goal (2026-12-30): take work off the narrator/host AI's plate,
make it engine-dependent, save tokens, and give the AI headroom to craft
immersive stories. Batch B covers engine-dependence items #6 (anchoring
tables), #5 (structured choice metadata), #7 (reason-coded ops), #9
(brief v2 facts pack) and #2 (delta proposals + compact receipt).

**Status (1.16.1): spec + fixture + validator only.** Nothing in the
engine reads `test/fixtures/engine_inputs.json` yet. Per the division
of labor, Muse ships tables/fixtures/specs; ChatGPT wires the
interfaces named in each section. Roadmap fit: 1.11 RESOLVE/CHOICES,
1.13 INTEL and 1.14 commerce have since shipped; the intel choice
pool + brief facts here are shaped for the 1.17 PARITY wiring, and
price bands remain guard bands for host proposals, not a shop
system. Mods/sockets stay excluded.

Originally verified against main `99a83ada` (1.12.1+29); framing
re-reviewed against main 1.16.1+34 (`ea0225e`), 2026-12-30. Anchors used below are
existing engine constants, not new inventions: check targets
routine 40 / challenging 75 / extreme 110 and XP 250/750/2000
(`tools/progression.py` TIER, `lib/core/action_resolution.dart`);
opposition profile bounds rating 1–200, vitality 1–500, attack 1–100,
range near/far (`progression.duel`); faction contract risk terms
routine/sensitive/critical → rep/IP (5/10, 10/20, 15/30) and fee bound
0–1,000,000 (`tools/factions.py` TERMS); faction tiers
Master 80 / Elite 55 / Veteran 30 / Member 15 / Initiate 5 /
Neutral −9 / Rival −29 / Hostile (`factions.TIERS`); crew roles
pilot/navigator/engineer, skill 0–20, pay 0–10,000, wages added per
voyage leg (`tools/flight.py`); gear bonus ladder E2 D3 C4 B6 A9 S12
(named +3) and desk STOCK prices 150–2,000 at roughly 75–500 credits
per bonus point (`factions.STOCK`); consumable heal dice 2d6 (E) to
10d6 (S) (`test/fixtures/consumables.json`).

## #6 Anchoring tables

Today the host invents foe rating/vitality/attack ("assign plausible
values", `docs/progression.md`), contract fee, crew pay, check
difficulty and every ordinary action's minutes. The fixture replaces
invention with lookup + clamp. The host still chooses *which* row
applies (rank, role, kind, tag) — that is story judgment — but never
the numbers.

- **Foe bands, role × rank (35 rows).** Ranks E–EX (the Gate ladder),
  roles Anchor/Hunter/Control/Elite/Guardian (the Gate loot-pool
  roles, so a Gate foe and its loot pool share vocabulary). Base
  rating E35 → EX115 tracks the check targets: an E foe sits below a
  routine check, a C foe (55) is a fair fight for a starting character
  (attribute pair ≈ 50, accuracy ≈ 74 + (power − rating)/2), S/EX
  demand gear and perks. The documented training-sentry example
  (rating 62, vitality 50, attack 19) lands between C and B, as a
  mid-game opponent should. Role modifiers: Anchor −4 rating/+40%
  vitality/−2 attack (near), Hunter +4/−15%/+3 (far), Control
  0/−25%/−1 (far), Elite +8/+20%/+4, Guardian +6/+60%/+2 (near).
  Rows are materialized in the fixture; the formula is recorded so
  the validator can recompute every row. Wiring (ChatGPT): when the
  host establishes an opposition profile it supplies `{rank, role}`
  (or the engine derives rank from the Gate/mission) and the engine
  stamps rating/vitality/attack/range; a host-supplied profile outside
  the band is clamped or rejected, never silently accepted.
- **Contract fee/risk by mission kind (24 rows).** Eight kinds
  (courier, escort, retrieval, investigation, negotiation, rescue,
  sabotage, bounty) × the three existing risk terms. Fee bands are
  anchored to the one worked example in `docs/factions.md` (sensitive
  faction contract, fee 700 — inside the sensitive bands) and to desk
  prices: a routine job pays roughly one E/D item, a critical bounty
  pays toward a ship upgrade (2,000–5,000). Each row also carries a
  deadline in days. The existing settlement math is untouched: fee is
  still multiplied by the standing bonus in `factions.settle`; the
  table only bounds what fee may be signed. Mission XP kinds
  (main 3,000 / faction 1,500 / side 750) stay as they are — kind here
  is the contract's work type, orthogonal to the XP kind.
- **Crew pay by role/skill (12 rows).** Per voyage leg, matching how
  `flight.quote` already adds wages to the fare. Skill bands 0–4 /
  5–9 / 10–14 / 15–20 (the 0–20 career skill range); a master pilot
  at 420/leg stays well under the galaxy tariff (850) so crew is a
  real cost, not the dominant one. Wiring: `crew_offer.pay` must fall
  in the band for the recruit's role skill, or the offer is rejected
  with the band in the message.
- **Difficulty rubric by objective tag (21 rows).** Tags map to
  (domain, base difficulty) across the four check domains. Five
  modifiers shift one step each (witnessed by authority, deadline
  pressure, target alerted: +1; prepared with evidence/gear, helper
  present: −1), clamped to routine–extreme. The host picks the tag
  and declares modifiers; the engine derives difficulty, so the host
  no longer picks pass/fail by picking the tier. Objective identity
  and the no-double-count rule stay host-verified as today.
- **Action → minutes (28 rows).** Ordinary actions get fixed costs
  (talk 5, search a room 15, slice a terminal 20, sleep 480, …).
  Flight bands/lanes already own interstellar time and are not
  duplicated. Wiring: `action_rules.minutes` defaults from this table
  by action tag; an explicit host value outside ±50% of the table is
  rejected.

## #5 Structured choice metadata + choice pools

A choice becomes `{op, domain, difficulty, minutes, requires[],
targetId}` plus its label. Selection then implies the delta: the
engine knows whether resolution is needed (op is check/combat/gate/
reason-op), what it costs (minutes, requires), and what it touches
(targetId) without re-reading prose. In linked Play this turns
`requiresResolution` classification into a lookup; in the folder path
it extends the director's existing `action_rules` (which already
carries actor_id/mission_id/minutes/credits) with op/domain/difficulty
instead of inventing a parallel shape.

The fixture ships **32 engine scaffolds, 8 per domain**
(social/intel/travel/gate). Each scaffold has a label template with a
`{target}` slot, an op, a difficulty where the op is a check, minutes
drawn from the action table (validator-checked), and `requires`
tokens (`item:…`, `credits:<band>`, `promise:open`,
`mission:completed`). The engine can offer scaffolds verbatim —
filling `{target}` from present NPCs/places — and the AI optionally
rewrites labels for voice; a rewritten label keeps its metadata, so
pre-filtering by gear/promises/deadlines (which `decisionBrief`
already detects after the fact) happens before display.

Overlap check (done before authoring): the Story Forge approach pool
(observation/dialogue/protection/exchange/intervention/patience) is a
scene-approach draw, not a choice pool; story-bank `actions` are
case-specific prose; the PR #11 pressure fixtures pin director
behaviour, not choice vocabulary. These scaffolds are the missing
generic layer and duplicate none of them. Wiring (ChatGPT): director
emits metadata beside each label; narrator contract accepts
`choices: [{label, op, domain, difficulty, minutes, requires,
targetId}]` with plain strings still accepted during migration
(engine assigns `op: story`).

## #7 Reason-coded ops

On an ordinary turn the host can currently set credits, vitality,
Force, inventory, NPC status or location directly and the Python
layer ratifies it. The fixture defines nine reason-coded ops —
buy, sell, loot, heal, rest, bribe, fine, reward, travel-local —
each with its field set, the state it may touch, a band, and its
minutes (from the action table). Bands:

- **buy**: price inside the item's tier band (E 80–450 … S
  5,000–15,000, anchored to desk STOCK and the bonus ladder);
  consumables use their own lower band (E 15–60 … S 1,000–3,000);
  named items ×2. Desk STOCK prices remain authoritative where a
  desk sells the item; the band guards generic commerce until 1.14.
- **sell**: 40–60% of the buy band midpoint value.
- **loot**: item must come from the Gate loot pool for the rank/role
  or an established cache; named items never loot from a pool.
- **heal**: the consumable's own dice (fixture lists the medical
  line E 2d6 → S 10d6, recomputed from the consumables fixture by
  the validator); the item is consumed. No use/consume op exists in
  the engine yet — this is its contract, landed as fixture first.
- **rest**: short rest 60m → +5 vitality/Force; sleep 480m → full;
  clinic 120m → full for a 100–400 fee. (Condition/recovery state is
  Batch C #11; rest rates here are the input it will consume.)
- **bribe / fine**: bands by risk/severity (20–100 up to
  500–2,500), so a checkpoint bribe and an Aegis Accord fine stop
  being arbitrary numbers. Warrant/debt records are Batch C #10.
- **reward**: fee inside the #6 contract band for kind × risk.
- **travel-local**: walk 15m/0cr, speeder 5m/10–40cr, transit
  25m/5–15cr; interstellar travel stays with the flight ledger.

Guard rule: a proposal that directly changes `character.credits`,
`character.vitality`, `character.force`, `inventory`, `npcs.status`
or `context_pack.loc` is rejected unless the change is produced by a
reason op or an existing resolver (check, combat, mission, gate,
faction, flight, management — all exempt, they already settle
exactly once). Wiring (ChatGPT): validator in the commit path beside
`progression.run`/`factions.run`, same receipt pattern.

## #9 Brief v2 facts pack

`decisionBrief` (`lib/core/scene_brief.dart`) already projects
missions, promises, observations and gear checks. Brief v2 adds the
facts the narrator currently re-derives or invents, as a pure
projection — no new state:

- `equipped_totals`: effect → total bonus from equipped registry rows
  plus unlocked skills (the same sum `progression.effects` computes;
  folder mode sends item name strings today, so the AI guesses).
- `equipped_items`: slot, name, effect, bonus and the registry
  description (capped at 80 chars), so equipped gear has character
  without the AI inventing it. 21 registry descriptions are empty;
  those rows project `description: ""` until the sheet fill lands —
  the brief must not invent text.
- `inventory`: name, quantity, condition per row (string items
  project quantity 1, condition `unknown`; map items use their
  quantity/condition fields, matching `availableItems` handling).
  Capped at 24 rows.
- `missions`: id, title, stage (the mission's `stage` field when
  present, else `active` — the stage machine itself is Batch C #10),
  and `minutes_until_deadline` from the meeting time and saved clock
  (the countdown `decisionBrief` already computes for meetings).
- `factions`: key, rep, tier name and next threshold
  (`{tier, at, points_away}`, null at Master) from `factions.TIERS`.
- `present_npcs`: visible NPCs at the current location (cap 8) with
  a disposition band from the social ledger's reliability score
  (−5…5 → hostile/wary/neutral/warm/trusted) and their open promise
  terms when one exists. Band wording only — the disposition engine
  that *moves* these scores is Batch C #8.

The fixture carries a golden snapshot → golden brief pair, computed
by simulation from the registry data; the validator recomputes the
equipped totals/descriptions from `assets/gear_registry.json` so the
golden cannot silently stale. Wiring (ChatGPT): extend
`decisionBrief` with these keys (additive; existing consumers ignore
unknown keys) and surface the same projection in the folder brief.

## #2 Delta proposals + compact receipt

Host proposals currently echo complete replacement records: the
append-only history check forces the entire event list to be
re-emitted every turn, and preview prints the full snapshot. The
delta format replaces echo with typed ops:

- `append-event` — one history event (engine stamps action_id, turn,
  day, time; host supplies action + prose).
- `patch-record` — `{record, path, value}` against an allowlist
  (scene objective/prose/choices, mission stage, intelligence
  observations/questions). Forbidden paths are exactly the guarded
  state from #7 plus history/clock/ledgers, which only their owning
  resolvers may move.
- `set-clock` — `{minutes}` delta only; the engine computes day,
  local time and deadline countdowns (as `decision.prepare` already
  does for director choices).
- `move-item` — `{item, qty, from, to}` for inventory/custody moves.
- `reason-op` — one #7 op, settled and band-checked by the engine.

Envelope keeps today's exactly-once machinery: `action_id`,
`expected_revision`, `checkpoint`, plus `deltas[]`. Preview returns a
**compact receipt** — revision, checkpoint, one line per applied op,
a field-level diff (path, from, to), and credit/minute totals —
instead of the full snapshot. `chat_entry.py` already returns a
compact receipt for decision proposals; this generalizes it.
Wiring (ChatGPT): `campaign_save.commit` accepts `deltas` beside
`records` during migration, expands them into records inside the
lock, and runs every existing validator/resolver unchanged on the
expanded result. The save format does not change.


## Engine computes every derivative (Nathan, 2026-12-30)

> All calculations, formulas, for derivative need to be handled by the
> engine and the AI use the results.

Batch A carries the narrator-facing rule in the unified core policy
(never calculate/derive/estimate; narrate around a missing number or
request resolution; never invent or reverse-engineer hidden inputs).
This batch carries the inventory and the tables. Fixture
`formula_inventory` is the machine-readable version of this table
(evidence paths included per row); `anchoring.derived_tables` holds
the worked-example contracts for the domains the original anchoring
tables did not cover.

| Domain | Was AI computing? | Engine owns now via | Status | AI receives | Withheld |
|---|---|---|---|---|---|
| damage_health | partly: foe rating/vitality/attack invented ('assign plausible values'); damage itself engine-rolled | engine: progression.duel + foe_bands table (this fixture) | formula exists; foe inputs now tabled; brief totals added | damage dealt/taken, vitality current/max + band, foe condition band | foe rating/vitality/attack, accuracy, dice, defense total |
| skill_checks_difficulty | yes: host picked difficulty tier, which picks pass/fail and XP tier | engine: score/target/XP; difficulty from rubric table (this fixture) | formula exists; difficulty selection now tabled | success/failure + margin band, Force cost, XP gained | score, target, attribute pair, perk/gear bonus breakdown |
| prices_fees_pay | yes: contract fee, crew pay, ordinary prices invented within wide bounds | engine: factions.settle/STOCK, flight wages; fee/pay/price bands tabled (this fixture) | settlement formulas exist; input bands now tabled (commerce schema stays 1.14) | price paid, fee due/paid, wages total, credits delta | standing bonus %, tier band edges, desk minimums |
| travel_time_fuel | no for interstellar (flight.quote); yes for local travel time/cost | engine: flight.quote BANDS x LANES; local travel in reason_ops | formula exists; result-only contract + worked examples added | minutes, fuel burn, fare+wages total, arrival clock | band/lane multipliers, drive class, crew skill inputs |
| xp_progression_leveling | no: awards and level curve engine-owned; host chose difficulty/mission kind feeding them | engine: progression.award/target; award tables documented here | formula exists; award inventory + level targets added; gate XP ladder divergence flagged | XP gained, level, XP-to-next, AP pool, crate/skill unlocks | level-target recurrence, duel XP gap formula |
| disposition_deltas | yes: trust/respect/loyalty/attraction are display metrics no op moves; only promise reliability moves | Batch C #8 (cross-reference, not duplicated here) | deferred to Batch C; this fixture only projects the band | disposition band + one earned callback (Batch C) | reliability score and delta table (Batch C) |
| faction_standing | partly: host set fee/risk; standing/IP/adjusted fee engine-settled | engine: factions.settle/adjustment/TIERS | formula exists; brief carries tier + points-away | tier name, points away, rep/IP delta, adjusted fee | tier thresholds table, reward % derivation |
| economy_market_movement | no in sandbox sim (network.dart); yes for ordinary shop prices in folder play | engine: Galaxy.nextDay/Market.quote; folder prices via reason-op bands | formula exists sandbox-side; result-only contract + price band added; folder commerce schema stays 1.14 | price + cheap/fair/dear band, wage, stock band | galactic index, stock/supply, corruption, tax, kickbacks |
| time_passage_deadlines | yes: host set every ordinary action's minutes and deadline arithmetic | engine: clock advance + countdowns; action minutes tabled (this fixture) | clock formula exists; action costs now tabled | new day/time, minutes until deadline, overdue band | absolute minute arithmetic, o66 internals |
| loot_rarity_rolls | no for crates/gate pools (seeded draws); yes for ad-hoc loot grants | engine: GearTables.drawLoot weighted pools; progression.crate; reason-op loot guard | formula exists; weight/quality contract documented here | item names + rarity/tier band, material yield count | weights, roll, seed, pool composition |
| crafting_yields | n/a: no craft op exists; AI could be tempted to invent yields/times | spec here + crafting fixture (399 recipes); wiring ChatGPT/station system later | spec-only: weakest-link tier, fixed yield, minutes by tier; no roll | result item + tier, materials consumed, minutes | recipe material list beyond the chosen craft, substitution math |
| ship_crew_stats | partly: crew pay/skills/loyalty host-established; derived ship stats engine | engine: flight capacity/drive/refuel/repair/upgrade/incident formulas; crew pay tabled | formulas exist; derived-stat contract + examples added | hull/fuel current+capacity, drive, quote totals, repair/refuel price | upgrade levels, crew skill/loyalty inputs, incident risk % |
| gate_scaling | no: Gate.generate compiles population/scaling; AI only requests locks | engine: Gate.generate + gate_actions target; foe bands align ranks E-EX | formula exists; scaling inventory added; E-S vs E-EX rank drift flagged | rank, room count, cleared/held result, XP/yield/material | pressure, target, inhabitant level/hp, trait draws |
| warrant_bounty_amounts | yes: no warrant record type; bounty/fine amounts invented (fine band tabled here) | Batch C #10 records + Aegis Accord fixture; bounty-by-class spec here | spec-only amounts; record/lifecycle deferred to Batch C | warrant stage, custody class, bounty amount due/paid | evaluation subscores, injury-dock arithmetic |
| prison_classification_scores | n/a yet: five-score evaluation exists only in Aegis fixture; AI must never score | engine (future): Aegis classification bands; spec cross-referenced here | spec-only; scoring wiring with 1.12 SOCIAL/1.13 INTEL + Batch C warrants | custody class + housing/restraint/review-days result | five subscores and total (secrecy: class only) |

Derived-table notes (fixture `anchoring.derived_tables`, validator
recomputes every worked example):

- **Travel/fuel** already had a formula (`flight.quote` BANDS ×
  LANES); it is now a result-only contract with examples. Local travel
  was the AI-invented part and is in reason ops.
- **XP/progression**: check/mission/duel/gate award tables and the
  level-target recurrence are inventoried; brief v2 now carries
  XP-to-next so nobody subtracts. **Flag:** Dispatch gate XP
  (`gate.dart`, E 300 … EX 30,000 with night/bleeding multipliers)
  and folder `GATE_XP` (E 350 … EX 25,000) disagree — Nathan/ChatGPT
  pick the canonical ladder; the AI receives XP gained either way.
- **Market movement** already runs engine-side in the sandbox
  (`network.dart` quote/index/nextDay); the AI gets price + a
  cheap/fair/dear band, never index/stock/corruption. Folder shop
  prices stay reason-op guard bands until the 1.14 commerce schema.
- **Loot/rarity**: weighted gate pools and crate quality edges are
  seeded engine draws; weights/rolls/seeds are withheld, item +
  rarity band is the result. Ad-hoc loot grants go through the
  reason-op guard.
- **Crafting yields** are spec-only (no craft op yet): deterministic
  yield of 1, weakest-link result tier from the crafting fixture,
  minutes by result tier, named items loot-only. No success roll for
  the AI to adjudicate.
- **Ship/crew derived stats**: capacity, drive, refuel/repair/upgrade
  prices, wages and crew growth are existing `flight.py` formulas,
  now contracted with examples; crew pay itself is tabled above.
- **Gate scaling**: rooms, extra jobs, inhabitant level/HP/pressure,
  room target and material yield are `Gate.generate`/`gate_actions`
  formulas; the AI receives rank and result. Rank drift E–S
  (`gate.dart`) vs E–EX (pools/foe bands) remains scan item #31.
- **Warrant/bounty + prison classification**: amounts by custody
  class and injury-dock bands are specified here against the Aegis
  Accord fixture's classification bands and capture doctrine
  (paid on live remand, docked for injuries, voided for a corpse
  without a lethal-threat finding). Warrant records/lifecycle and
  disposition movement are Batch C (#10/#8) — cross-referenced, not
  duplicated. The five evaluation subscores and their total are
  withheld; the AI receives class, stage and bounty amount only.
- **Damage/health in brief v2**: `character_derived` adds credits,
  vitality/Force current+max+engine-computed percent+band, level,
  XP, XP-to-next and AP to the golden brief, so the narrator quotes
  results instead of deriving percentages or remainders.

Wiring (ChatGPT): brief/receipt projections emit result+band fields
and drop formula inputs from provider payloads; host proposal
validation rejects AI-supplied derived values (ratings, targets,
totals, countdowns) the same way reason ops reject direct state
deltas. No new save fields are required for the result-only
contracts; crafting/bounty amounts land with their systems.

## Token impact

Measured = counted chars in this PR's simulation (tok ≈ chars/4);
estimate = scan estimate, not re-measured.

| Item | Impact | Basis |
|---|---|---|
| #2 delta vs whole-record echo | 83,067 → 598 chars/proposal in simulation (~20,600 tok saved) | **Measured** on a synthetic late campaign (200 events, 60 NPCs, history+NPC records echoed). Upper bound: a turn touching only history still echoes 69,308 chars (~17,300 tok). Scan estimate for typical late-campaign turns: 2k–10k tok/turn |
| #2 compact receipt vs snapshot preview | 83,145 → 490 chars (~20,700 tok) | **Measured**, same simulation |
| #5 choice scaffolds | 100–180 output tok/turn; 300–800 host tok/turn | Estimate (scan). Engine offers 6 scaffolds; AI rewrites at most 2 labels instead of authoring 6 choices + rules |
| #6 anchoring tables | ~500–1k tok/session of doc teaching + per-turn judgment | Estimate (scan). "Assign plausible values" guidance and fee/pay/difficulty reasoning leave the host prompt |
| #7 reason-coded ops | ~1–2k tok/session of caveats | Estimate (scan) |
| #9 brief v2 | Spends ~150–250 tok/turn of facts; saves 300–700 tok/turn of re-derivation | Estimate (scan); golden brief in fixture is the size reference |

Batch A cut the sandbox call ~40,200 → ~5,500 tok. Batch B is the
host-side counterpart: the AI stops inventing inputs and echoing
state, which is where folder-campaign tokens actually go.

## Validation

`tools/cross_reference.py` gains a presence-aware `inputs.*` section:
foe rows recomputed from the formula and checked against duel bounds
and rank/role monotonicity; contract/crew/rubric/action rows checked
for coverage, band ordering and overlap-free skill bands; choice
pools checked for domain coverage, op vocabulary, minutes matching
the action table and unique ids; reason-op bands checked against the
gear bonus ladder, desk STOCK prices and the consumables heal line;
brief golden recomputed from the registry; formula inventory covers all 15 domains with evidence and withheld inputs; every derived-table worked example (travel quote, level targets, market quote/band, loot weights, crafting weakest-link, ship prices, gate target/yield, Aegis class/bounty) recomputed; brief character-derived percents/bands/XP-to-next recomputed; delta example checked
against the op vocabulary, patch allow/forbid lists and receipt
totals; canon locks (Force vocabulary, no hidden-place routing in
templates). Waivers stay 0.

## Decisions for Nathan

1. **Foe/fee/pay numbers are calibration, not canon.** Bands are
   anchored to existing constants, but the exact values (e.g. EX
   Guardian rating 121/vitality 304; critical bounty up to 4,500)
   are yours to tune before ChatGPT wires clamps to them.
2. **Rest rates** (+5 per short rest, full on sleep/clinic) pre-date
   the Batch C condition ledger; if recovery should be slower, say
   so before #11 builds on them.
3. **Sell fraction 40–60%** and named-item ×2 buy multiplier are
   placeholders for the 1.14 commerce schema; the guard bands can
   tighten then without changing the op shape.
4. **Disposition band words** (hostile/wary/neutral/warm/trusted)
   project existing reliability scores only; Batch C #8 decides how
   scores move.

5. **Gate XP ladder divergence** (Dispatch `gate.dart` vs folder
   `GATE_XP`) and **bounty-by-class amounts** (500/1,500/4,000/10,000)
   are calibration/canonical calls for Nathan before wiring; crafting
   minutes by tier likewise.
