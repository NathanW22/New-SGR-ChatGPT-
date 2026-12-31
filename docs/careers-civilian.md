# Careers: civilian / professional paths + combos (A-032)

> Stamp: audited against main 1.20.0 (`25b30e7`), rebased on 1.20.1 (`839ac5e`, #55-#61 merged), 2026-12-30. WIDTH
> pre-fill: fixtures are provisional, no runtime code reads them, and
> every verb/state/progression decision below is a LENGTH wiring spec
> for ChatGPT (primary). Nathan outranks both. Engine calculates all
> fees, margins, caps, splits and unlock eligibility; the narrator
> never prices, ranks, or grants.

## Audit (before)

No PC class/career roster exists on main: 0 career paths, 0 starting
kits in shipped code. What exists, and what this build extends:

| Surface | Count | Evidence |
|---|---:|---|
| NPC ambition aims / live steps | 12 / 36 | `tools/ambitions.py` PATHS (+12 alternate exercises) |
| NPC journey tracks | 6 | pilot, medic, broker/slicer, engineer, soldier/hunter, generic |
| NPC compiler role pools | 7 | engineer, merchant/broker, medic, pilot, archaeologist/relic, martial/scout, generic |
| Starting-kit backgrounds (A-024, PR #56) | 6 | field, pilot, medic, engineer, scout, broker (48 kits) |
| Check domains / perks | 4 / 5 | social, engineering, duel, force |
| Vendor profiles (A-024) | 10 | eligibility ceilings, tier caps B/C/D/E |
| Crafting recipes / materials | 467 / 33 | weakest-link tier rule; 2 legendary recipes retired loot-only |
| Seed role hits (211 NPCs) | pilot 4, slicer 1, engineer 3, medic 4, merchant 3, broker 13, diplomat 3, scout 7 | archaeologist/beast/droid/entertainer 0 by role string |

## Roster decision (after)

Built (10): `pilot`, `slicer`, `engineer_crafter`, `medic`,
`merchant_trader`, `diplomat`, `scout_ranger`, `archaeologist`,
`beast_handler`, `droid_specialist`. The first eight are existing or
compiler-implied; beast handler (Animal Bond FRC-0020, beast
families/materials) and droid specialist (droid repair line
CSM-6001..6006, droid materials/mods) are implied by gear/ability
data with 0 seed roles — flagged weak basis in the fixture.
`entertainer_gambler` has no repo evidence (0 roles, 0 gear, no kit
background, no domain) and is **flagged, not built**, pending Nathan
approval. No sheet additions were needed: all 100 gear anchors
resolve to existing table IDs.

## TLC template (per path, in `careers_civilian.v1.json`)

Fantasy/identity, entry gate, 5 ranks (tier bands E–A, unlock +
2 gear-anchor IDs per rank, engine-counted job gates 0/3/8/16/28),
6 core verbs, attribute pair + check domains, economy model with
engine-calculated margin band and cost categories, 3 hazards +
failure rule, reputation/faction, 3 rivals/peers, 12 content jobs
(title/hook/client/risk/pay band/verbs), 4 narrator cards,
6 ambition steps (witnessed evidence only), endgame/mastery.
Totals: 10 paths, 50 ranks, 120 jobs, 40 narrator cards,
60 ambition steps, 100 gear anchors (0 artifacts/abilities,
0 named/S anchors).

Economy bands are inputs, not prices: margin % bands per path
(e.g. merchant 5–40, slicer 30–70, diplomat 0–10 salary model)
plus fee bands by rank; the engine computes fee, costs and net
from rank, tier, standing and witnessed outcome. Crafting margin
inherits the weakest-link material rule; trade margin inherits
vendor profile tier caps. Calibration is Nathan/ChatGPT tuning.

## Combos (`careers_combos.v1.json`) — merge last

Canonical path list (18): the 10 above plus `bounty_hunter`,
`soldier_mercenary`, `duelist`, `assassin_infiltrator` (martial /
bounty, parallel groups) and `jedi`, `sith`, `nightsister`,
`force_adept` (Force group), referenced by ID only. Keep these matrix IDs stable. Read target from canonical_paths for external references. Group A owns Force paths and Group B owns martial paths. Soldier and infiltrator are provisional matches to soldier_trooper and covert_operative. No dedicated duelist path exists. All 17 duelist pairs remain blocked until an owner is approved. Do not infer a career from a skill, or grant any of these proposed effects. The 153 pairs cover the matrix inputs only.

Matrix: 153 unordered pairs = 44 signature synergies (named hybrid,
unlock, content hook, dilution) + 109 generic pairs (shared verbs,
cross-path referral, dilution cap). Rules: one primary (rank 5
mastery primary-only), one secondary; engine XP split 70/30 to cap;
secondary cap 3 (signature) or 2→3 (generic); hybrid unlock at
primary 3 + secondary 2; secondary gear anchors one tier band
below primary; reputation/heat never launder across paths; combos
never grant Force sensitivity; named canon gear stays owner-bound
in every combo.

## LENGTH wiring spec (ChatGPT)

1. Career state: primary/secondary path IDs, rank, verified-job
   counters, ambition step evidence — engine-owned, narrator-read.
2. Verbs: job accept/complete, rank trial, secondary switch
   (resets unlocks, keeps history), hybrid unlock check.
3. Economy: fee/margin/cost computation from fixture bands +
   vendor profiles + crafting weakest-link rule; receipts in brief.
4. Narrator brief: path, rank, next ambition step, 1 narrator card
   selected by scene — never the whole fixture.
5. Reconcile canonical IDs with bounty/A/B fixtures; renumber
   A-032 if a parallel build claimed it first.

## Validation

`careers_civilian_errors()` + `careers_combos_errors()` in
`tools/cross_reference.py` (presence-aware in `check()`), mutation
tests in `tools/test_cross_reference.py` (8 mutations: dropped
path/job/pair, artifact anchor, unflagged addition, self-pair,
count drift, Force grant). Canon lint: Force terminology only; no
source titles in data; no PC speech in narrator cards.
