# Aegis Accord · crime, warrants and Kaelor

The Aegis Accord (faction code `AEGI`; renamed from Aegis Concord,
2026-12-30) evaluates the cases the Republic will not touch, hunts
the people named in them, and holds the worst of them on Kaelor
(`LOC009`, prison `LOC026`). This doc is the design record. The
machine-readable tables live in
[`test/fixtures/aegis_accord.json`](../test/fixtures/aegis_accord.json)
as provisional data for the 1.12 SOCIAL and 1.13 INTEL interfaces:
nothing in the engine reads them yet, and
`tools/cross_reference.py` checks that every person, gang and class
in the fixture joins the seed.

## The mandate

Republic law enforcement refers specialized cases to the Accord:
Force-user offenders, gate-adjacent crimes, and suspects too
politically radioactive to hold in a Republic cell. The Jedi Order
refers fallen or rogue Force users beyond Temple discipline. Sector
governments refer under charter. The Accord also opens its own
cases, which is where the trouble starts: self-generated cases are
audited by the Republic liaison officer (REPU001 Liora Fen), and the
audit is scheduled, scoped and softened so the referrals keep
flowing.

Evaluation is five scores, each 0–5: **capability** (Force strength
and training), **harm** (done and credibly threatened),
**provenance** (who taught, armed, paid or aimed the offender —
corruption follows provenance, never a label), **flight** (risk and
outside support) and **influence** (reach inside and outside
custody). Chief Evaluator Ilya Corvath (AEGI011) signs the
disposition: monitor, refer back, warrant, capture, remand to
Kaelor, or sealed remand.

## Custody classes

| Class | Band | Housing |
| --- | --- | --- |
| Cresh | total ≤ 9, no score above 3 | General pods, work detail |
| Besh | total 10–16, or capability 4 | Locked pods, caged yard, non-contact visitation, inhibitor collar |
| Aurek | total 17–21, capability 5 with harm 4+, or bleed-linked | Single vault cells, droid meal delivery, restraint harness |
| Aurek-Sealed | total ≥ 22, assisted escape, or bleed-linked capability | The Quiet Tier: sensory-deadened isolation, droid-only service |

Classification Chief Petra Lin (AEGI015) owns the scores and the
review dates. Her signature is courted by everyone on the moon,
which is precisely the corruption surface: reviews can be nudged
for shot-callers who pay, and rivals can be nudged up a class
before a yard rotation.

## Warrants and hunting

The lifecycle is `referred → evaluated → warranted → tracked →
cornered → taken → remanded → closed`, each stage owned by a named
officer in the fixture. Warrant Master Dain Osker (AEGI012) issues
and closes; hunters Tamsin Rook (AEGI013) and Joren Hale (AEGI014)
work the field; Intake Sergeant Rurik Venn (AEGI020) receives.

Capture doctrine is one rule: **alive is the contract.** Surrender
is offered on record, non-lethal capture is attempted first always,
bounties pay on live remand and dock for injuries, and lethal force
requires an imminent lethal threat reviewed by the High Judge
within a day. A warrant on a player character runs the same stages
as pressure, never as narration: capture is a mechanical outcome,
and the player's speech and decisions are never written for them.

## Kaelor supermax

Modelled structurally on major US maximum and supermax facilities —
intake and classification blocks, locked pods around caged yards,
an isolation tier for the most dangerous, non-contact visitation,
pre-signed sentences on Sealed Row — with in-universe names
throughout. Force suppression is architectural, not mystical:
Mandalorian-pattern vault cells with no loose mass and no sight
lines, inhibitor collars fitted and charted by the prison medic,
sensory deadening on the Quiet Tier, and distance plus paperwork.
Kaelor is far, cold, and every transfer is sealed twice.

Wings and their staff are tabled in the fixture: transfer dock and
intake gallery, classification block, general pods, medical wing,
visitation block, Quiet Tier, Sealed Row. No new LOC rows: wings
live in lore and the fixture until a sub-site convention exists.

## Gangs inside

Seven blocs hold the social order the staff pretend to run. Each
has territory, a racket, a named shot-caller in the seed, rivals
and allies, a staff collusion point, and an outside channel —
because a gang that cannot reach the galaxy is just a pod, and the
ones that can are an INTEL problem.

- **Sun Remnant** (Black Sun chapter): contraband import and the
  prison ledger. Shot-caller Marek Voss (BLAC006). Tax war with
  the Table; colludes with the quartermaster.
- **Kajidic Table** (Hutt remnant): debt banking and protection.
  Borga the Hutt (HUTT006) banks commissary credit at ruinous
  rates.
- **Ashen Covenant** (Sith-leaning cult): doctrine and dread,
  preached through the vents. Vhal Morath (SITH011).
- **Green Circle** (Nightsister-descended): healing and herbs,
  real medicine and real poisons. Sefira Tal (NIGH007).
- **Penitents** (Jedi-adjacent fallen): take no racket, police
  their pod, break up debt collections — a problem for everyone
  selling contraband. Tomas Reil (JEDI007).
- **Iron Vow** (Mandalorian honor bloc): protection by contract,
  word kept once sold. Harkon Vess (MAND008).
- **Twice-Counted** (gate-touched): no territory, no racket;
  their value is what the bleed showed them, bought by every gang
  and by Accord intelligence.

Gang states run `truce → cold → tax_war → open_war → lockdown`.
Classification uses gang intel directly: rival shot-callers never
share a yard rotation, a tax war moves both leaders up one class
until it cools, and the Quiet Tier breaks wars by removing the
loudest voice.

## Corruption, rampant and ordinary

Nothing here is a dark-side aura. It is institutional, priced, and
auditable, which is worse. The fixture tables six hooks, each with
a named owner and an audit trigger: the quartermaster's cut
(AEGI017 Aldo Bren taxes contraband at the dock), classification
for sale, the visitation market, bounty skimming in the warrant
office, the liaison audit that looks away, and Quiet Tier reviews
traded for information. Every hook names what would expose it, so
1.13 INTEL can wire exposure as a mechanic instead of a mood.

## What is wired, what is fixture

Wired now: seed NPCs (staff, liaison, 14 inmates with crimes of
record), LOC009/LOC026 lore, doctrine and catalog mandate text,
narrator cards, four story cases (`referral`, `warrant`,
`shotcaller`, `audit`), and validator coverage. Fixture only:
classification bands, warrant stages, prison structure, gang table
and states, inmate scores, corruption hooks. When a crime or
warrant interface lands, it should consume the fixture shapes —
seed IDs and faction codes already join — and retire the fixture
deliberately, per the parallel-development rules.
