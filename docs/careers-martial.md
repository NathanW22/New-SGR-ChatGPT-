# Careers — martial / underworld paths (Group B)

Nathan directive 2026-12-30: every class/path/job/career gets the same
TLC as bounty hunting. This is Group B (martial/underworld). Bounty
hunter is built in parallel and is **not** rebuilt here. WIDTH:
fixture + validator + docs; career verbs/rank state are ChatGPT
LENGTH wiring (board A-031). Engine calculates pay, heat, standing
and rank gates; the narrator receives results and never narrates PC
speech.

Fixture: `test/fixtures/careers_martial.v1.json`
(`careers.martial.v1`, provisional, no engine reads it yet).
Validator: `careers_martial_errors()` in `tools/cross_reference.py`
+ 7 mutation tests.

## Audit (main 1.20, 25b30e7)

Evidence surfaces checked: `lib/core/npc_catalog.dart` (24 factions,
classes + 3 paths each), `tools/ambitions.py` (12 aims x 3 steps +
12 exercise rows x 3 = 72 ambition steps), PR #56 fixtures (48
starting kits = 2 x 24 factions, 96 faction role loadouts = 4 x 24),
`docs/factions.md` standing gates (5/15/30/55/80), PR #60
`accord.heat.v1` bands (clear/noted/inquiry/wanted/hunted/
sealed_hunt/aurek_manhunt), shipped 10-skill table
(`tools/progression.py`), gear CSV v10 IDs.

| Path | Before | Evidence | After |
|---|---|---|---|
| Mandalorian Warrior | classes+paths, 2 kits, 4 loadouts; 0 ranks/jobs | MAND Warrior/Clan Warrior; Clan/Honor/Foundling Duty | 5 ranks, 12 jobs, 6 ambition, 3 cards |
| Soldier / Trooper | 0 literal class; officer/vanguard classes only | REPU/SEPA Officer, REDR Security Officer, RUNR Vanguard | 5/12/6/3 (flagged implied) |
| Smuggler | class in 2 factions; 0 ranks/jobs | CRIM/HUTT Smuggler, VAGA Freighter Captain | 5/12/6/3 |
| Spy / Infiltrator / Assassin | operative classes; 0 ranks/jobs | SHBR/NOCT/BLAC/REPU operative+intelligence classes | 5/12/6/3 |
| Crime / Gang Enforcer | class in 4 factions; 0 ranks/jobs | CRIM/HUTT/BLAC Enforcer, SHCO Tribute Enforcer | 5/12/6/3 |
| Aegis Accord Agent | 8 classes, mandate, prison; 0 PC ranks/jobs | AEGI classes, Security/Intelligence/Custody paths | 5/12/6/3 |
| Republic / Separatist Operative-Officer | officer classes; 0 ranks/jobs | REPU/SEPA Officer/Intelligence/Logistics | 5/12/6/3 |

**Flagged absent (not invented):** Imperial and Rebel
operative-officer paths — no Imperial/Rebel faction exists in the
24-faction catalog (era is Republic vs Separatist; Imperial/Rebel
gear rows exist in sheets, factions do not). Sith Assassin is a
Force path and belongs to the Force group, not here; the covert
path above is the non-Force operative.

## Template (every path, uniform)

Fantasy/identity · entry requirements (3) · 5 ranks with unlocks,
standing gates 5/15/30/55/80 · core-loop verbs (>=6) · skill
synergies (shipped 10 skills only; no weapon-effect skills, per the
progression.py rule) · gear progression by rank (76 sheet-ID refs,
tiers E-A, never named/S stock) · economy (income bands
routine/sensitive/critical + costs) · danger/failure states with
`accord.heat.v1` interaction · reputation/faction interactions ·
3 rival/peer hooks · 12 seed jobs (E2/D2/C3/B3/A2, LOC + sponsor
faction + verb + twist) · 3 narrator cards · 6 ambition steps ·
endgame/mastery.

Totals: 7 paths, 35 ranks, 84 jobs, 42 ambition steps, 21 narrator
cards, 76 gear refs, 21 distinct LOCs, 13 sponsor factions.

Design notes: lawful paths (Mandalorian clan work, soldier, Aegis,
officer) add 0 heat for lawful acts and full heat for unlawful ones;
underworld paths (smuggler, covert, enforcer) trade heat against
notoriety that survives fines — paying clears the bounty, not the
name. Aegis income is live-remand only (corpse without a
lethal-threat finding voids it), per the Aegis mandate. Rank is
standing-gated, not XP-gated, so faction play and career play are
the same loop.

## Wiring spec (ChatGPT LENGTH)

1. Career state: path id, rank, standing source faction, ambition
   step; rank-up check = standing gate + ambition step complete.
2. Job board: draw from `jobs[]` by sponsor standing + tier;
   engine prices pay from the path economy bands (routine/
   sensitive/critical align with faction contract risk).
3. Heat: witnessed job complications emit offenses into
   `accord.heat.v1`; unwitnessed covert acts surface as cold cases.
4. Narrator: inject only the matching card + engine results
   (band, pay, standing delta), never the whole fixture.
5. Gear: rank requisition lists are eligibility, not grants;
   grant/shop verbs stay with A-024 sourcing wiring.

Merge order: rebased onto post-#61 main (A-024..A-028 merged);
merge alongside the parallel career-group PRs, union rebases
expected in validator/board/fixtures README.
Board ID A-031 assumes A-029/A-030 are claimed by the parallel
bounty/Group A builds; renumber at integration if taken.
