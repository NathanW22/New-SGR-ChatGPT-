# Frontline class TLC · A-043

Nathan directive 2026-12-31: all classes get the bounty-hunter revamp
TLC. This group: Berserker, Guardian, Fighter, Jedi Knight, Sith
Warrior (CLS-01..05), plus Bounty Hunter (CLS-14) audited against the
template with gaps filled only. Fixture:
`test/fixtures/classes_frontline.v1.json` (`classes.frontline.v1`).
No engine code reads it yet; class verbs and rank progression wiring
are ChatGPT LENGTH.

**Dependency:** A-039 creation defaults (PR #76) plus Nathan's
class-name correction (final plain names, 15 classes incl. Grey Jedi
and Dark Jedi; SGR_Classes 15 / SGR_Perks 258 live). This fixture uses
final names and stable CLS IDs only, so it merges after #76 and the
name fix in any order relative to sibling class groups; union rebase
expected on assignments, fixtures README, cross_reference and tests
(A-042 stealth/support class TLC, PR #78, is the sibling pattern).
Dark Jedi (CLS-15, frontline group in the corrected table) was not in
this group's assignment and still needs its TLC pass.

## Audit before

Per frontline class at class level: 1 short description, 4 verbs,
1-3 career mappings, 2 kit affinities, 0-3 FRC affinities, 4 class
perks and 11 signature perks (A-039). Ranks, specializations, seed
jobs, narrator cards, ambition steps, path combos and trait
affinities: 0 each. Mapped careers (A-030/A-031) already carry
career-level ranks/jobs/cards; this pass adds the class layer above
them without duplicating career rows.

Bounty Hunter before: 7 ranks, 4 licence tiers, 5 houses, 36
contracts, 12 rivals, 8 narrator cards, 6 ambition steps, 12 danger
events, 6 reputation types, 18 gear rows (A-029). Gaps against the
template: identity block, explicit specializations, FRC counterplay,
mastery/endgame block, explicit failure states, 11-path combos,
trait affinities. Those only are filled here; contracts and payout
model are untouched.

## Supplied after

Per frontline class: identity (fantasy/promise/tokens/tells/
anti-fantasy), entry, 6 ranks with trials, 4 specializations, core
loop (8 verbs, 5 steps, 3 decision points), 5-6 FRC
synergies/counters inside the 95 roster, gear progression E-S from
canonical sheet IDs at sheet tier (72 refs total; S tier carries no
refs because named canon is owner-bound loot only, A-025), economy
(income/costs/sinks, provisional bands), 5 danger/failure states with
recovery, reputation tracks plus 4 faction stances, 4 rival hooks on
seed NPC IDs, 12 seed jobs covering tiers E-S at public locations,
8 narrator cards, 6 ambition steps, mastery titles/trials/legacy,
11 path-combo identities, 6 trait affinities on TR IDs.

Totals: 5 classes, 30 ranks, 24 specializations (incl. 4 Bounty
Hunter), 60 seed jobs, 44 narrator cards (incl. 4 Bounty Hunter gap
cards), 30 ambition steps, 66 path combos (incl. 11 Bounty Hunter),
20 rival hooks, 29 danger/failure states, 32 FRC synergies, 36 trait
affinities.

Design anchors: Berserker fury is a tracked state with a reckless
tradeoff and a spent crash, not a permanent buff; Guardian protection
is active (intercept/cover/evacuate) with oath strain as failure;
Fighter mastery is the transition between answers; Jedi Knight and
Sith Warrior mirror each other (disarm/mediate vs break/seize) with
corruption by provenance and witnessed choice only, never automatic
for Sith rows. Hidden path/perk modifiers stay hidden: the validator
scans authored prose for digits and stat codes. No PC speech, no
source-game titles in data, engine calculates all pay/standing.

## Sheets

No sheet rows added: SGR_Classes (15) has no depth columns, and
sibling class groups are building in parallel. Recommendation for
ChatGPT/Nathan: one SGR_Class_Depth table (plus CSV and manifest row)
minted once all class groups land, sheet-first from the group
fixtures, instead of four colliding schemas. Class seed jobs are not
career jobs and were not appended to SGR_Career_Jobs (300).

## Wiring spec (ChatGPT LENGTH)

1. Class rank progression: standing source per class (dread name,
   charge trust, professional name, order standing, collective
   standing), rank trials as gated checks, specialization choice at
   the rank ChatGPT sets; perks (A-039) and career ranks (A-030/031)
   stay separate axes.
2. Core-loop verbs per class as choice scaffolds in combat/escort/
   mediation scenes; narrator cards as context-assembly cues keyed by
   cue_key; never PC speech.
3. Seed jobs into the job board by tier/location/issuer with
   provisional reward bands reconciled at economy calibration;
   failure consequences as state, not narration only.
4. Gear progression as sourcing guidance from canonical tables only;
   S-tier aspiration resolves through owner-bound canon loot (A-025)
   or masterwork crafting, never vendor stock.
5. Bounty Hunter gap rows merge into bounty.hunting.v1 consumption:
   specializations as house-adjacent choice, FRC counterplay in
   target generation, path combos at creation, trait affinities in
   the trait offer.
6. Validator `classes_frontline_errors()` is presence-aware in
   `check()`; 20 mutation tests pin roster names, counts, coverage,
   hidden-modifier leaks, S-tier refs and counts recompute.
