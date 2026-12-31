# Class TLC — stealth + support · A-042

Nathan directive 2026-12-31: all classes get the bounty-hunter revamp
TLC. This group covers stealth (Operative CLS-06, Scout CLS-07,
Sentinel CLS-08) and support (Consular CLS-09, Engineer CLS-10,
Scholar CLS-11), with Nathan's verbatim names and short descriptions
from creation defaults (A-039, PR #76 plus its class-name fix).
Fixture: `test/fixtures/class_tlc_stealth_support.v1.json`
(`class.tlc.stealth_support.v1`). No engine code reads this yet;
class-system wiring is LENGTH.

## Audit baseline (before)

Creation defaults gave each class a name, one-line description, four
verbs, career mapping (two to three of 26 careers), two starting-kit
affinities, zero to three ability affinities, four class perks and
eleven signature perks. No ranks, specializations, core loop, seed
jobs, narrator cards, ambition steps, rivals, or mastery existed for
any class; bounty hunting (A-029) was the only revamp-depth template.

## After (per class, uniform)

Identity and fantasy, three entry routes, six ranks, three
specializations, an eight-verb core loop in five phases, four Force
synergies by canonical ability ID, gear progression across tiers E
through S using canonical unnamed item IDs only (named canon items
stay NPC-owned, never class gear), economy income/sinks with a
provisional pay-band token, four danger/failure rows, three faction
reputation rows, three rival hooks on seed NPCs, twelve seed jobs
banded by rank, six narrator cards, six ambition steps, a mastery
line, eleven path-combo identities (one per creation path), and six
trait affinities by canonical trait ID.

Totals: 6 classes, 36 ranks, 18 specializations, 72 seed jobs, 36
narrator cards, 66 path combos, 24 Force synergies, 18 rival hooks.

Design notes: stealth fun is unseen control (Operative), being ahead
of the map (Scout), and vigilance rewarded (Sentinel); support fun is
breadth as power — the Consular changes what a scene can become, the
Engineer makes mastery audible, the Scholar is right in time.
Research sources were report-only and never entered the data; no
source titles appear in the fixture.

## Rules held

- Hidden modifiers stay hidden: the validator scans every
  player-facing string for digits and stat codes. Numbers, thresholds
  and amounts are engine-owned; pay bands are provisional tokens
  pending economy calibration, like career/bounty bands.
- Item sourcing from canonical gear tables only; no invented items,
  no named canon gear in progression examples.
- Canon locks: the Force, never magic (validator lint); no player
  character speech in narrator cards; rival hooks reference seed
  NPCs without rewriting them.
- Width only: no new core system is built here. Ranks, specialization
  choice, job boards and mastery are content seams for LENGTH.

## Wiring spec (ChatGPT LENGTH, dependency order)

1. Merge PR #76 (A-039) and its class-name fix first; this fixture
   keys on CLS-06..CLS-11 and Nathan verbatim names. Independent of
   PR #77 (A-040). Parallel class groups may need a union rebase in
   `tools/cross_reference.py`, `docs/assignments.md` and the fixtures
   README; renumber A-042 at merge if another group took it.
2. Class progression state: rank thresholds, specialization choice
   point, ambition-step tracking, mastery unlock — engine owns all
   numbers; fixture supplies names, privileges and order only.
3. Job board surface: seed jobs by rank band, routed through existing
   career jobs (300) and bounty contracts where they overlap; do not
   duplicate career job rows.
4. Narrator context: inject the active class's cards plus the current
   path-combo identity line; keep hidden modifiers out of briefs.
5. Gear: resolve progression examples through the gear registry;
   starting kits stay the A-024 canonical kits named in entry.
6. Sheets: no sheet change in this PR (fixture-first until receiving
   code exists, per width protocol). After wiring, mirror seed jobs
   to a canonical sheet with CSV export and read-back if ChatGPT
   wants sheet-canonical job rows.

## Judgment calls (ChatGPT may amend)

- A-042 claimed as next free after A-039/A-040, allowing for parallel
  class groups; renumber at merge if taken.
- Six ranks per class (bounty template has seven; six keeps class
  rank distinct from career/bounty ladders).
- Force synergies for non-Force classes (Operative, Engineer) are
  optional attunement flavour, not a requirement to be Force-sensitive.
- Sentinel is grouped stealth per creation defaults, built as
  watcher/hunter rather than a second Jedi Knight.
