# Class TLC, unique group · A-043

Nathan directive 2026-12-31: all classes get the bounty-hunter revamp
TLC. This group is Just a Girl (CLS-12), Grey Jedi (CLS-13) and Dark
Jedi (CLS-15). Bounty Hunter is A-029 and is not rebuilt here.
Fixture: `test/fixtures/class_unique_tlc.v1.json`
(`class.unique.tlc.v1`). No engine code reads it yet; class state,
rank promotion, job draw, pay and narrator-card injection are LENGTH.

## Audit baseline

Main 1.21.0, with PR #76 (A-039) in flight: 15 classes, 11 paths,
258 perks (60 class + 33 path + 165 signature), 37 canonical sheets,
26 careers, 80 traits, 95 abilities. Before this fixture, each of the
three classes owned exactly: 1 roster row, 4 verbs, 2–3 career
mappings, 2 kit affinities, 4 class perks and 11 signature perks.
Class-owned ranks, specializations, seed jobs, narrator cards,
ambition steps, rival hooks and danger states were all zero; the
shared depth lived in careers/traits/abilities, referenced here by
canonical ID and never duplicated.

Dark Jedi sits in the frontline group in the A-039 roster and in the
unique group for this TLC pass, per Nathan's grouping. Its
description, "Power without masters.", is Muse-proposed and pending
Nathan confirmation; the validator pins that flag so it cannot
silently become canon.

## What fun means here

- **Just a Girl** is a name-unlock chassis about a wartime life:
  being underestimated, knowing the street, carrying people through.
  The loop is notice → gather → move through the war → protect →
  account honestly → repair the street. She is not a romance label,
  not a companion class and not defined by any NPC. Presentation is
  player-chosen. Consent/agency is validator-pinned: adults only,
  fade-to-black, refusal final, PC never forced, fees never buy
  consent — on the class and on every seed job. Her Force rows are
  mundane counterplay (witnessed, never learned): she has no Force
  tradition and no corruption track.
- **Grey Jedi** walks between light and dark as discipline, not as a
  power unlock. The fun is refusal and proportion: hear both sides,
  witness, choose the proportionate tool, pay the balance cost,
  refuse ownership. Synergies span light and dark inside the 95
  roster; balance is not immunity and dark-tool use is a witnessed
  choice with reputation consequences.
- **Dark Jedi** is power without masters: fallen or self-taught,
  kneeling to no council, collective or throne. The fun is claiming
  and holding — territory, teaching, ground — and answering
  challengers, with the standing question of what the power is for.
  Dark alignment is not automatic corruption; corruption follows
  provenance and witnessed choice only, and redemption without
  erasure stays open.

## Supplied depth (per class, x3)

Identity with `not_this` bounds, entry (Just a Girl: `name_unlock`),
6 ranks (standing 0/15/30/50/70/90, each with unlocks, gate and a
witness), 4 specializations with tradeoffs, 6-step core loop with
fail-forward, FRC synergies (Grey/Dark 12 learned each; Just a Girl
3 counterplay rows), gear progression E–A by canonical sheet ID with
S owner-bound hand-placed only, economy on provisional pay bands
(E 80–250 … S 18000–60000 credits, engine computes final pay),
6 danger/failure states with recovery, 3 reputation tracks plus
6 faction interactions, 6 rival hooks (archetypes plus seed hooks
CRIM011 / AEGI013 / AEGI014; no new seed NPCs invented), 12 seed jobs
(2 per tier, public LOC ids only, consent guard on every job),
8 narrator cards (no PC speech, no hidden-modifier leaks),
6 ambition steps (never granting rewards), mastery with 3 routes,
11 path-combo identities keyed to the A-039 signature perk for that
exact class/path pair, and 8 trait affinities by canonical TR id
including a flaw.

Totals: 18 ranks, 12 specializations, 36 jobs, 24 cards,
18 ambition steps, 33 combos, 24 trait affinities, 18 rivals,
18 danger states, 18 gear-tier rows, 27 FRC rows.

## Corruption and attunement

Provenance-based, never a template stat, never automatic — for Grey
and Dark Jedi exactly as for artifacts (A-026). Attunement refs point
at the trait-depth attunement rows and never auto-corrupt. Accord
heat follows witnessed crime, not thought or alignment. Recovery
routes (meditation, service, surrendering a tool, witnessed refusal,
redemption without erasure) are part of the class, not an exit tax.

## Wiring spec (ChatGPT, LENGTH)

1. **Class state:** persist `class_id`, rank, standing, chosen
   specialization and reputation tracks beside the A-039 creation
   record. Hidden modifiers stay hidden; nothing in this fixture is
   player-facing except names, titles, job titles and card cues,
   which the validator already scans for modifier leaks.
2. **Promotion:** rank gates are standing plus a witnessed deed;
   the `witness` field names who can attest. No promotion by grind
   alone, no demotion by doctrine — standing moves on witnessed
   outcomes only.
3. **Job draw:** seed jobs are a board seed like the bounty board:
   draw by tier with `rank_min` gates, replace completed jobs from
   the same tier band, keep the consent guard on every generated
   successor job. Final pay is engine-computed from `base_credits`,
   terms, danger and reputation; bands are provisional pending
   economy calibration against bounty/career pay.
4. **Narrator cards:** inject by `trigger`, at most one class card
   per scene, honoring every `never` token. Cards describe the
   world around the character; they never write PC speech.
5. **Gear:** grant only through existing sourcing surfaces
   (starting kits, vendor stock, loot pools, crafting) by sheet ID.
   S-tier named canon gear stays owner-bound and hand-placed
   (A-025); it is never class issue.
6. **Corruption:** route every corruption change through the
   provenance/witnessed-choice path (A-026). Class, alignment and
   attunement alone never move it.
7. **Sheets:** no sheet change in this PR. SGR_Classes/SGR_Perks
   stay canonical for roster/perks (A-039). When receiving code
   exists, export this depth to sheets under your schema and
   regenerate the fixture from CSV, per the table-manifest sync
   direction (A-038).

## Acceptance

Validator `class_unique_tlc_errors()` in `tools/cross_reference.py`,
presence-aware in `check()`, with 25 mutation tests in
`tools/test_cross_reference.py`. Independent replica: 0 errors,
0 dangling FRC/trait/gear/perk references against the canonical
tables. Repo code was not executed by Muse; CI and integration are
ChatGPT verification. Zero waivers.

Merge order: after PR #76 (A-039) — this fixture references CLS-12/
13/15 and `PRK-SIG-*` ids from the corrected 15-class roster — and
independent of PR #77 (A-040). Sibling class-TLC PRs union-rebase in
assignments, fixtures README, data-authoring, cross_reference and
tests; board ID A-043 follows A-042 (stealth/support, PR #78).
