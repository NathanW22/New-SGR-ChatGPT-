# Trait depth (A-035) — wiring spec for ChatGPT

Status: WIDTH supply, stacked on PR #68 (`claude/d013-d014-traits-pursuit`,
A-034). Merge after #68. Nothing here is read by the engine yet; the
fixture is provisional until the LENGTH seams below exist. Nathan
outranks both AIs; every balance number marked *Nathan's call* stays
provisional until he rules.

Fixture: `test/fixtures/trait_depth.v1.json` (`trait.depth.v1`,
revision `pilot_b1`), validated by `trait_depth_errors()` in
`tools/cross_reference.py` with mutation tests in
`tools/test_cross_reference.py`.

## What the data supplies

| Family | Rows | What it adds over the pilot_b1 bank |
|---|---:|---|
| `identity_traits` | 8 | Proposed TR0073–TR0080 for the career holes (Sith, Nightsister, Mandalorian, beast handler, entertainer, gambler, dancer, criminal/Aegis). Chosen or earned only, never inferred from species, outfit, or faction. Each carries an edge and a paired cost |
| `card_depth` | 72 | Every bank card: axis, paired cost (burdens: paired edge), opposite pair or a stated reason for none, trigger/reaction tags, lockable flag, respec route, portrait cue, narrator card ref. 13 symmetric opposite pairs |
| `background_depth` | 12 | One refusal (`will_not`) per bundle with a workaround cost, a starting contact type, and a starting heat modifier. A refusal is never a hard lock on progression |
| `burden_depth` | 12 | Trigger weight 1–5, payoff routes (pay down / confront / embrace), two complication seeds each |
| `burden_complications` | 24 | Concrete seeds with choice routes drawn from the six bank actions and a bounded heat delta |
| `milestone_chains` | 8 | Seed → proven → capstone chains; the capstone unlocks a verb or route, never a percentage |
| `career_affinities` | 26 | Every career path: two affinity traits, one friction trait (78 links). Affinity eases entry and standing; friction raises strain. Neither bars a path |
| `flaw_offers` | 18 | Habit-triggered offers: three repeats of a tagged behaviour, boon action against penalty action, declining costs nothing, five-gate cooldown before re-offer. Combat/social/economy/Force/heat axes all covered |
| `npc_reactions` | 36 | Six archetypes (law/Accord, underworld, Force tradition, civilian, faction military, droid) × six tag-keyed rules: stance, access, price, and heat deltas. Reactions follow the visible trait and the witness, never private history |
| `synergy_rules` | 24 | 12 synergies (+1…+5%) and 12 anti-synergies (−1…−5%), all counted toward the cap. Anti-synergy adds strain or reduces efficiency; it never silently nullifies a trait |
| `evolution` | 36 | Twelve lines × seed/proven/defining stages with rising evidence thresholds and portrait stage cues; stage three locks |
| `respec_routes` | 8 | Diegetic services (meditation retreat, therapy droid, mentor retraining, re-licensing board, story-event reinvention, Accord record-scrub, clan/tradition rite, debt-broker settlement). One trait at a time, locked traits cost triple, background/identity change only by story event, corruption untouched |
| `attunements` | 12 | One active slot (canon set, place, mentor, artifact bond), swapped only at its source, percent inside the cap. A canon set and an artifact bond cannot stack |
| `force_modifiers` | 12 | Trait → control/cost/corruption-risk/meditation modifiers. Traits never grant abilities and never auto-corrupt; corruption stays provenance-based |
| `accord_heat_rules` | 6 | Trait → heat gain, liaison access, record-scrub cost, surrender terms, prison reputation, hunter quality. No trait lowers heat and raises payout together |
| `cap_proposal` | 1 | 25% total, +5% burden headroom, 30% hard ceiling, sub-caps combat 15 / social 15 / economy 10 / Force 10, diminishing returns past 15% on one axis. *Nathan's call* |
| `narrator_cards` | 122 | Show / react / never for 72 bank traits, 8 identity traits, 24 complications, 18 flaw offers. No digits: the narrator never invents numbers, never speaks for the character, never labels beyond the evidence |

## LENGTH proposals for ChatGPT (in dependency order)

1. **Bank schema**: admit `source: identity` (or an equivalent opt-in
   identity slot) so TR0073–TR0080 can enter the bank; until then they
   live only in this fixture. Creation must keep the no-inference rule:
   identity is picked or earned, never derived.
2. **`identity_strain` scalar**: evidence that contradicts a defining
   trait (opposite pairs in `card_depth`, career friction) accrues
   strain; thresholds force a choice — coping burden, trait evolution,
   or a relief scene. Engine computes; narrator receives the band.
3. **Burden trigger roll**: per session or gate, roll against
   `trigger_weight`; a fired burden draws one of its complication
   seeds and prices the choice routes. Payoff routes decrement weight;
   embrace converts the burden along its evolution line.
4. **Flaw-offer flow**: the evidence log counts tagged behaviours;
   at threshold three, present the offer once. Accept is permanent
   boon plus penalty; decline starts the cooldown and costs nothing.
   Log both outcomes as receipts, replay-safe like trait evidence.
5. **Attunement slot state**: one active attunement per character,
   swap only at source, percent counted inside the cap, canon-set
   attunement occupying the slot (A-025 sets). Meditation contact and
   Force-ghost events read the slot, not a stack.
6. **Service transactions**: respec routes as in-world transactions
   with credit/time/standing/heat costs, one trait per transaction,
   locked multiplier, cooldown. Early free re-pick after the first
   gate is *Nathan's call*.
7. **Cap enforcement**: engine-side quote already caps at 25%; extend
   to per-axis sub-caps, burden headroom, and diminishing returns
   exactly as `cap_proposal` states, showing the arithmetic on the
   character sheet. Values are *Nathan's call*; the shape is the
   proposal.
8. **Reaction and portrait surfacing**: NPC reaction rules and
   portrait cues join the narrator brief under the existing diet —
   defining traits plus the triggered trait per scene, cues only for
   what a witness could observe. Consent rules for social careers are
   untouched by this fixture.

## Balance decisions left to Nathan

- 25% cap final value; +5% burden headroom yes/no; sub-cap split.
- `identity_strain` scalar yes/no, and its thresholds.
- Early free re-pick after the first gate yes/no.
- Whether backgrounds can ever change outside a story event.
- Identity traits TR0073–TR0080 entering the bank at all.

## Judgment calls made in this supply

- Card count grows by exactly the 8 career-hole identity traits and
  nothing else; depth over padding. They are fixture-only until the
  bank schema admits them.
- Career matrix: 26 × (2 affinity + 1 friction) = 78 links over 40
  distinct affinity traits. Covering all 72 cards as affinities is
  arithmetically impossible in 52 slots, so the validator requires
  every identity trait to be an affinity instead.
- Milestone chains cover 8 of 13 paths; the single-stage NPC career
  paths (protection, practice, contracts) wait for their stage-two
  cards rather than inventing stages here.
- Evolution lines are 12 defining traits, not all 72; milestones
  already evolve by stage replacement.

## Compatibility note for 1.20.3

This proposal follows the verified pilot_b1 bank. The 72 active card references match the bank by ID and source family. Reserve TR0073 through TR0080 until an opt-in identity schema exists. The additional headroom, strain changes, portrait cues and narrator prompts are proposals. Never infer a trait from a faction, grant equipment from a portrait cue or override an earned result. Live public response savings remain capped at 25%.
