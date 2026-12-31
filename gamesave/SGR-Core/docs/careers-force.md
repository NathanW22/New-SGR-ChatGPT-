# Force career paths (A-030)

Nathan directive (2026-12-30): every class/path/job/career gets the
same care as bounty hunting. This is Group A, the Force traditions.
Fixture: `test/fixtures/careers_force.v1.json` (`careers.force.v1`),
provisional until a career verb exists. Nothing in the engine reads
it yet; wiring is ChatGPT LENGTH (board A-030).

## Audit (main, 1.20.0)

Roster found in `lib/core/npc_catalog.dart`, seed and kits:

| Path | Catalog classes | Catalog paths | Kit | Seed NPCs |
|---|---|---|---|---|
| Jedi Order (JEDI) | 10: Guardian, Consular, Sentinel, Healer (+ Jedi-prefixed duplicates), Librarian, Temple Artisan | Light Side, Jedi Discipline, Gate Containment | Temple issue (5) | 9 |
| Sith Collective (SITH) | 8: Warrior, Assassin, Alchemist, Relic Seeker (+ prefixed/legacy-wording duplicates) | Dark Side, Sith Mastery, Succession | Collective issue (5) | 14 |
| Nightsister Clan (NIGH) | 7: Witch, Spirit Binder, Clan Guardian, Shadow Huntress, Ritualist, Herbalist (+ prefixed duplicate) | Clan Duty, Clan Prophecy (+ legacy ichor wording, A-008) | Clan supplies (5) | 8 |
| Independent Force Adept (NONE) | 1 class among 22 unaffiliated classes | Independence, Professional Mastery, Independent Practice | none | 0 dedicated |

Before this build each path had: a class list, 3 path strings, one
5-item kit pool, doctrine, and the shared 95-ability roster
(FRC-0001..FRC-0095, A-015) with no per-path structure. Ambitions
were the 12 generic aims in `tools/ambitions.py` with 12 practice
exercises; no rank ladder, job board, economy or failure states
existed for any Force path.

Flagged additions (not in the catalog, marked in the fixture):
Temple Guardian as a Jedi specialization (implied by Temple Guard
gear CLO-6013 / ARM-5087) and the grey-wanderer framing of the
Independent Adept (no grey label exists in the catalog). Excluded:
FORB Keepers of the Forbidden — a ritual cell, not a Force
tradition in the catalog; left to its own group.

## What each path now carries

Uniform template, 4 paths: fantasy/identity, entry requirements,
specializations (20 total, each with signature FRC IDs), 5 ranks
with unlocks (20), 8 core-loop verbs, 10 FRC synergies (40, all
inside the 95 roster, none of the 3 not-learnable plot devices),
gear progression by table ID (50 rows, E-A only — S-tier named
canon gear stays owner-bound per A-025), economy as engine payout/
cost tokens (no invented credit numbers), 6 danger/failure states,
6 faction interactions, 4-5 rival/peer hooks on seed NPC IDs,
12 seeded jobs per path (48 total; tiers E8/D12/C12/B8/A4/S4
across 24 public locations and 15 factions; never LOC027/028/
032/033), one narrator card per rank (20; never PC speech),
6 ambition steps (24), endgame/mastery.

Design shape, in counts: Jedi verbs negotiate/shield first and
duel last, with Council censure as the failure axis; Sith verbs
scheme/terrorize/usurp, with master betrayal and succession
challenge as the failure axis; Nightsister verbs commune with
ichor, bind threads and bargain debts, with clan debt/prophecy as
the failure axis; the Adept improvises odd jobs under recruiter
pressure, with debt and exposure as the failure axis. Corruption
on every path is provenance and witnessed choice only, never
automatic for a tradition.

## Wiring spec (ChatGPT, LENGTH)

1. Career state per character: path id, rank 1-5, standing,
   ambition step, job receipts. Promotion on witnessed deeds, not
   narrator assertion; engine calculates payout from
   `engine:payout:career_force:<tier>` tokens.
2. Job board draw: 12 seeded jobs per path as the template pool;
   rank gates tier (rank 1: E-D, rank 3: to B, rank 5: S).
3. Ability grants stay with A-015 wiring; synergies here are
   learn-source hints, not grants.
4. Gear issue from the existing faction kits; progression rows are
   quartermaster/rite unlocks, never vendor stock for named canon.
5. Narrator receives rank card + standing + job hook only; no
   numbers, no PC speech.
6. Confirm or drop the two flagged additions before either becomes
   selectable; alias the legacy catalog wording per A-008.

## Verification

Validator `careers_force_errors()` in `tools/cross_reference.py`
(presence-aware wiring beside the A-015 block) plus 9 mutation
tests in `tools/test_cross_reference.py`: dropped path, dropped
job, hidden-site job, not-learnable synergy, S canon gear in
progression, automatic corruption, invented payout, canon wording,
counts drift. Repo code was not executed by Muse; an independent
checker recomputed the fixture clean, all 9 mutations bite, and
every FRC/gear/NPC/LOC reference resolves against the sheet CSVs
and seed (0 dangling). Validator 0/0 and CI are ChatGPT's
integration verification.

Merge order: rebased onto main 839ac5e (integrating #55-#61);
after the bounty career PR and sibling career groups as they land; union rebases expected
in `tools/cross_reference.py`, `tools/test_cross_reference.py`,
`test/fixtures/README.md` and this board. Sibling career groups
share only those four files; fixtures and docs are per-group.
