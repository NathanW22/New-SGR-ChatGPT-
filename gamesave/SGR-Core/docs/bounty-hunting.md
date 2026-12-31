# Bounty hunting career (A-029)

Nathan directive 2026-12-30: bounty hunting as a satisfying, profitable,
dangerous class/path/career. WIDTH supplies data, fixture and validator;
career verbs are LENGTH for ChatGPT (spec at the end). Merge order: after
#60 (accord heat, A-028) and #61 integration; union rebase on shared files
(assignments board, fixtures README, cross_reference, its tests).

## Shape of the career

A named target, not a mob. Investigation before violence (intel 0-5,
alert 0-10), preparation counters target traits, confrontation is a choice
(surrender, bribe, spare, extort, recruit, fake death, flee, fight), rivals
race the same puck, and failure continues the story: the target flees, the
rival collects, the issuer double-crosses, the hunter gets posted.

Two reputations, kept separate: guild standing (0-100, competence and code)
and notoriety (0-100, fame that makes targets flee, bribe or ambush; at 70+
independent hunters may take a contract on the hunter). Reputation type tags:
professional, ghost, butcher, honorable, merciless, code_breaker. Accord
heat (accord.heat.v1) is a third track, referenced not duplicated: bands
clear/noted/inquiry/wanted/hunted/sealed_hunt/aurek_manhunt, black-market
floor 40, aura floor 70, independent hunters engage at 10,000cr bounty.

Entry: guild registration, 250cr licence fee (most of the 300cr start),
no active Aurek warrant. Licence tiers unlicensed/provisional/licensed/
sealed gate contract tier and set the guild cut (0/15/10/5 percent);
unlicensed work has no legal cover. Seven career ranks, Puck Runner to
Guild Legend, standing-gated, unlocking board tiers, Accord capture terms,
carbonite transport, sealed pucks and named hunts. Five houses give
specialties: Remand (alive capture), Long Eye (tracking), Slab (carbonite
transport), Quiet Door (discretion/surrender), Red Ledger (dead terms).

Guild code: deliver as specified, no poaching a claimed puck,
confidentiality, no collateral contracts, proof before pay. Breach costs
standing; expulsion posts the hunter on the board they broke.

## Payout reconciliation (three scales, one table)

| Existing scale | Maps to |
|---|---|
| Contract fees: routine 200-500, sensitive 500-1,400, critical 1,400-4,500 | Tier E, D, C dead/either base bands exactly |
| Aegis warrant formula: alive approx 375-11,250 by custody | Capture terms on E-C alive bands (300-9,000), danger/bonus headroom to the warrant ceiling |
| Accord heat offense bounties 150-250,000 (price on a criminal) | Posts the contract, is not hunter pay; B tier starts at the 10,000cr independent-engagement threshold; S alive ceiling 400,000 only for sealed named hunts |
| Gear prices E80-450 ... S5,000-15,000; start 300cr | One clean C contract funds B gear; one B contract funds A gear |

| Tier | Dead/either base | Alive multiplier | Alive band | Licence | Rank |
|---|---|---|---|---|---|
| E | 200-500 | 1.5x | 300-750 | provisional | 1 |
| D | 500-1,400 | 1.75x | 875-2,450 | provisional | 1 |
| C | 1,400-4,500 | 2.0x | 2,800-9,000 | licensed | 2 |
| B | 4,500-12,000 | 2.5x | 11,250-30,000 | licensed | 3 |
| A | 12,000-35,000 | 3.0x | 36,000-105,000 | sealed | 5 |
| S | 35,000-100,000 | 4.0x | 140,000-400,000 | sealed | 6 |

Net = round(base x terms x danger x (1 + bonuses) x (1 - guild cut)) -
costs. Terms: dead 1.0, either 1.25, retrieval 1.5, alive/capture the tier
multiplier. Danger: none 1.0 to faction-protected/Force-user 2.0. Bonuses:
speed +10%, discretion +15%, clean +20%, no collateral +10%. Costs ledger:
travel, intel bribes, gear consumed, medical, ship repairs, licence and
informant fees. Net can go negative: a cheap contract badly run loses
money, which is the danger half of profitable. Engine computes every
number; the narrator receives results.

Alive is harder and pays 1.5-4x because it is the career: binders, collars,
carbonite, transport risk, a prisoner who is a person in the hold.

## Content supplied

- Hunter gear, sheet-first, 18 items: Accessories CLO-6099..6108 (binders
  E/D/C/B, tracking fobs D/B, inhibitor collars C/A, carbonite frame B,
  portable carbonite unit A), Consumables CSM-9201..9206 (stun nets E/D/C,
  tracker puck, carbonite charge, sedative darts), Mods ENM-0029/0030
  (prisoner hold restraint rig, carbonite regulator). Prices in the fixture
  catalog, inside gear anchors. Ship prisoner hold is a fixture-only flag:
  no ship schema exists, so the hold is transport state (rig + frame), not
  a sheet item. Accessories category `utility` is new (sheet was clothing
  only); flagged for Nathan/ChatGPT.
- Fixture `test/fixtures/bounty_hunting.v1.json` (bounty.hunting.v1): path,
  4 licence tiers, 7 ranks, standing/notoriety, 6 reputation types, guild
  code (6 rules), 5 houses, 5 contract types, payout bands/formula,
  reconciliation, heat reference, target generation (26 archetypes, 12
  trait/counter pairs, 6 protection levels, twists), tracking loop (6 intel
  levels, 8 intel actions, 4 alert bands), 8 confrontation outcomes, 12
  danger events, 36 seed contracts (6 per tier, all 5 terms, 8 issuer
  factions, posting hubs LOC023 Mos Eisley / LOC007 Nar Shaddaa), 12 rivals
  (seed hooks CRIM011, AEGI013/014, HUNT001/002/006 plus 6 originals),
  5 guild NPC hooks, 8 narrator cards, 6 ambition exercise steps (no
  reward words), 14 golden payout cases.
- Validator `bounty_hunting_errors()` + 10 mutation tests: band
  monotonicity, alive premium recompute, contract completeness/coverage/
  base-in-band/gating, heat band match, item price anchors, counter refs,
  golden recompute, exercise reward-word lint, source-title lint, Force
  lock wording. Presence-aware in check(); waivers stay 0.

## Danger summary

Escorts and fortified safehouses, alert-driven traps and flight, rival
ambush and rival-collects-first, transport breakout, carbonite failure,
issuer double-cross, fraudulent pucks on unlicensed boards, licence
violations, faction retaliation, wrong-target risk at low intel, and a
bounty on the hunter at notoriety 70+ or code breach. Injury docks alive
pay; collateral harm costs standing and adds Accord heat.

## LENGTH wiring spec for ChatGPT

Verbs/state (yours): `board_list` (refresh per hub, expiry, rival pressure),
`contract_claim` (licence/rank gate, poaching lock), `intel_action`
(intel/alert deltas, costs), `confront` (outcome table), `transport`
(breakout/stasis checks), `settle` (proof check, payout formula, standing/
notoriety/reputation deltas, exactly-once receipt), `rival_tick` (progress
per day by rival_pressure), `code_breach` (expulsion, hunter posted).
Persist: licence, standing, notoriety, reputation tags, claimed contract,
intel/alert per contract, rival progress, costs ledger. Generator draws
archetype x crime x location x protection x twist x terms from the fixture
tables; named hunts hand-authored. Tuning flagged for Nathan/ChatGPT:
alive multipliers, guild cuts, entry fee, S alive ceiling above the heat
table, notoriety-70 hunter-on-hunter threshold.
