# Careers: social-charisma paths (A-033)

Nathan directed (2026-12-30) that entertainer/gambler — flagged not built in
A-032 for zero repo evidence — plus dancer and companion be built for PCs/NPCs
with high seduction/charisma/manipulation builds, at the same depth as bounty
hunting (A-029) and Groups A–C (A-030/031/032).

## Audit (main 1.20.1)

- 0 PC career paths on main; seed role hits for entertainer/gambler: 0.
- No CHA attribute: **SEN** carries charisma/seduction/manipulation; check
  domain is `social`. Social Force abilities: FRC-0011 Force Empathy,
  FRC-0002 Mind Trick (alignment/drift rules of A-030 apply; Mind Trick used
  to compel intimacy is coercion, an Accord crime — see doctrine).
- Venues exist as vendor/market surfaces (A-024: 10 profiles, 27 markets);
  cantinas, Hutt palaces, casinos, theatres, pleasure yachts are job venues.
- Gear gap closed sheet-first: 16 accessories CLO-6109..6124 (instruments,
  costumes, sabacc/pazaak decks, chance cubes, patron ledger, perfume
  atomizer, etiquette datapad, chip case, loaded-card detector, disguise kit,
  couture attire, marked-card sleeve) + 4 consumables CSM-9207..9210.
  Accessories 108→124, Consumables 73→77, CSV export v12, uniformity 0.

## Supplied (WIDTH, provisional fixture)

`test/fixtures/careers_social.v1.json` (`careers.social.v1`): 4 paths —
entertainer, gambler, dancer, companion — each 5 ranks (E–A), 5
specializations, 6 core verbs, 12 jobs (48 total), 4 narrator cards,
6 ambition steps, gear anchors by table ID, economy, danger/failure,
reputation, rivals, endgame mastery. Plus gambling system, reputation types,
and combo extension.

## Consent doctrine (hard rules, validator-pinned)

Adults only. Fade-to-black always; no explicit content in data or narration.
Seduction/manipulation influence interest only — they never override refusal,
commitments, or orientation. NPCs refuse finally; the PC is never forced.
Fees buy agreed time, performance, or company, never consent; a refusal ends
the engagement at the engine-settled partial fee. Boundary lists are filed and
house/agency-enforced; refusal carries no penalty from rank 1. Coercion,
debt-bondage, trafficking, and Force-compelled intimacy are Aegis Accord
crimes under accord.heat.v1 (A-028) with custody floors.

## Economy calibration

Pay bands sit at ~40–60% of the same-tier alive-bounty band (A-029: E
300–750, C 2,800–9,000, B 11,250–30,000) with narrower variance, compensated
by nightly repeatability, retainers, and far lower mortal risk. Entertainer
E 150–400 → A 10,000–25,000; dancer E 120–350 → A 9,000–22,000 (house cut);
companion E 200–500 → A 14,000–35,000 (discretion premium). Gambler is the
deliberate exception: session net can go negative (A −20,000–60,000), upside
approaching bounty bands. Engine computes all fees, margins, odds, payouts,
and debt; the narrator never prices or deals.

## Gambling system

5 games (sabacc, pazaak, chance cubes, podrace book, private high-stakes),
house edge 0–12%, cheating tools (CLO-6124) vs detection (CLO-6121 counters),
caught = ejection, seized winnings, venue ban, Accord fraud heat; debt spiral
with loan-shark interest, collection, and bounty posting via A-029 contracts.
Stakes capped by rank band, venue limit, and liquid credits.

## Danger and reputation

Obsessive patrons, blackmail, debt, faction/venue ownership, licensing raids,
rival performers and gamblers, trafficking-rescue hooks (bonded-contract
rescue under show/game/salon cover). Reputation types: beloved, professional,
mysterious, scandalous, untouchable, house favorite. Heat and standing never
launder across paths.

## Combos

Extends careers_combos.v1 (A-032: 18 paths, 153 pairs) after merge: 4 social
paths add 78 pairs (4×18 + 6 internal) = 231 pairs over 22 paths. 8 signature
pairs supplied (spy+entertainer Cover Act, smuggler+gambler House Runner,
diplomat+companion Salon Envoy, enforcer+dancer Venue Sovereign,
entertainer+gambler Headliner Banker, spy+companion Confidante,
dancer+entertainer Full Revue, bounty+gambler Puck Table). Same dilution:
primary-only rank 5, 70/30 XP, hybrid at primary 3 + secondary 2, combos
never grant Force sensitivity, consent doctrine binds every combo.

## LENGTH wiring spec for ChatGPT

Career verb + path state (rank, reputation type, venue standing), job board
refresh, performance/gambling resolution (engine deals and settles), patron
contract lifecycle, debt/marker ledger, licensing checks, combo matrix
regeneration to 22 paths/231 pairs, A-032 entertainer_gambler flag
reconciliation (not-built → built-by-A-033), pinned sheet_export regen for
Accessories 124 / Consumables 77.

## Verification

Repo code not executed by Muse. Independent checker: fixture clean, 8/8
mutations bite, gear IDs resolve against csv_export_v12. Validator 0/0 + CI
at integration is ChatGPT's. Merge after A-029..A-032; union rebases expected
in validator, tests, fixtures README, board.

## Integration boundary at 1.20.2

A-033 supplies proposals for the roles previously flagged by A-032. The base matrix stays at 18 inputs. Its expansion to 22 would have 231 distinct pairs. Six of the eight signature examples fit the expanded vocabulary. Smuggler and crime_enforcer belong to the martial proposal outside those 22 inputs. Keep their two examples separate until the matrix is widened. The 78 new combinations describe capacity, not completed content. A-033 references a newer gear sheet. Require exact shipped item and tier matches before enabling any gear. No grants, pay, games or career actions run from this proposal.
