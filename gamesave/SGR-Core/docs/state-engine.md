# State engine — Batch C1 (engine-dependence #8, #10, #11, #13–#16, #18)

Nathan's goal: take work off the narrator/host AI's plate, make it engine
dependent, save tokens, give the AI headroom for immersive stories. Third
batch, first half (state). **Spec + fixture + validator + one standalone
tool; no engine wiring in this PR** (division of labor: ChatGPT creates the
game; Muse adds data/fixtures/specs/tooling). Contract:
`test/fixtures/state_engine.json`, checked by the presence-aware `state.*`
section of `tools/cross_reference.py`. Roadmap: feeds 1.12 SOCIAL / 1.13
INTEL; provisional until the receiving interfaces land
(`docs/parallel-development.md`). Independent of PR #17 (Batch A) and
PR #18 (Batch B); all three touch `tools/cross_reference.py` (appended
presence-aware section before the placeholder sweep) and
`test/fixtures/README.md` (one added row), so whichever merges later needs
a trivial rebase of those two files.

## Hard rule (Nathan, 2026-12-30)

**All calculations, formulas and derivative values are handled by the
engine; the AI uses the results.** The AI never calculates, derives or
estimates a number. If a number is not in the brief or the engine
results, narrate around it or request resolution — never invent it.
Engine owns every formula below; the AI receives the result plus at most
a band/label, never the inputs to recompute. The fixture's
`formula_inventory` is the audit list for this batch's scope; Batch A/B
amendments cover context/anchoring policy separately and are not
duplicated here.

## #8 Disposition engine

Today `tools/social_life.py` EFFECTS (9 responses) is the only mover of
Trust/Respect/Loyalty/Rivalry/Attraction; everything else — saved,
insulted, paid, threatened — is AI prose memory. The fixture keeps those
9 rows verbatim (`existing: true`, validator-checked against
`social_life.py`) and adds 24 event codes in the same shape, each with
metric deltas, a reliability delta (existing −5..5 clamp), an optional
goal reaction (joining `tools/social.py` GOALS), and a witness scope.
Engine formula: `clamp(old + delta × repeat_factor, 0, 100)`,
repeat factor `[1, 0.5, 0.25, 0]` by same-code count in 7 days, so
farming one gesture stops paying. Narrator receives the band word
(hostile…devoted, with per-metric wording) plus one earned callback —
never raw scores for hidden ties. Attraction keeps the existing
adult + boundary guard; no new attraction codes.

Wiring (ChatGPT): social ops accept an event code; `social_life.interact`
applies the table beside EFFECTS; brief projection adds band + callback
per present NPC. Acceptance: golden in fixture (50/50/50 → 65/59/58,
bands warm/neutral/neutral) reproduces exactly.

## #10 Mission stage machine + warrant/debt records

Missions are unvalidated free-form JSON; warrants/debts have no record
type, and the Aegis Accord now needs them. Fixture: 10 stages, 11 guarded
transitions (fee stamped at acceptance from the Batch B contract table —
cross-referenced, not duplicated), objective checklist schema, deadline
days by kind (engine stamps `deadline_minute`; brief carries
`minutes_until_deadline`). Warrant record joins
`test/fixtures/aegis_accord.json` lifecycle owners (AEGI012 Warrant
Master) and custody classes; **bounty is an engine formula** —
`base[class] + 120×score_total`, +25% taken alive, −5%/injury point
capped −50% — stamped once, quoted by the AI, never recomputed. Debt
record: interest by creditor kind (guild/cartel/syndicate/private/
accord_fine), capped, recomputed on clock advance; AI receives
`balance_credits + days_to_due + stage`. Prison classification is also
formula-owned: five scores summed by the engine with the aegis fixture's
bands/overrides and review days; AI receives class + review date.
Corruption stays provenance-based throughout — no faction/template label.

Wiring (ChatGPT, 1.13 INTEL): validate mission records against the stage
machine in the commit path; add warrant/debt record types beside
missions; surface stage/countdowns/stamped amounts in `decisionBrief`.
Acceptance: fixture goldens (bounty 2,902 cr; cartel debt 2,000 → 2,480
at 45 days; 5 classification cases) reproduce from the formulas.

## #11 Conditions / recovery ledger

18 conditions (cause, effect token, recovery minutes, treatment joining
`consumables.json` names verbatim). Effective recovery =
`base × treatment_factor (0.5) × rest_factor (0.75)`, stamped at
application; clock advance expires; same code refreshes, never stacks.
AI receives condition + effect token + remaining band
(fresh/fading/nearly clear), never the arithmetic. Appearance injury
text derives from the condition code.

Wiring (ChatGPT): condition ledger beside vitality/Force; apply/expire
on clock advance; heal/rest reason ops (Batch B #7) consult treatment
rows. Acceptance: laceration treated+rested = 270 minutes golden.

## #13 Cards into the folder path, present-speaker selection

Folder mode gets no narrator cards today; sandbox selection is by
residency (13 cards at Coruscant) and the opening turn can have a null
location. Rule: location card for current `loc_id` (opening: home
`loc_id`, never null) + faction cards for speaking/acting NPCs' factions,
ranked speaking > present > resident, cap 3 (~200 tokens deliberate
spend). NONE stays uncarded; LOC027/028/032/033 cards are narrator-only
secrecy, never player routing; NOCT/FORB never confirm presence. Four
golden selections in the fixture.

Wiring (ChatGPT): `campaign_play.dart` context assembly calls the
existing `narratorCards()` with the selected IDs. Acceptance: goldens.

## #14 Dressing / bark / price / minor-actor injection

72 barks (24 factions × 3, joining doctrine codes), 68 dressing lines
(34 locations × 2, hidden four flagged narrator-only), price bands
(8 goods × location multiplier × standing factor — **engine stamps the
scene price snapshot; AI quotes the stamped figure or narrates around
price**), 24 minor-actor stubs (role + bark + venue; engine names them
from compiler pools at spawn, so unnamed shopkeepers stop causing dead
turns without inventing identities). Selection is deterministic per
scene (hash of scene id): 1 dressing line, ≤1 bark per speaking faction,
venue price snapshot, ≤1 minor stub. ~120 tokens/scene replacing
improvisation.

Wiring (ChatGPT): selector beside `narratorCards()`; injection into both
narrator paths. Acceptance: coverage joins (validator) + price golden
(medkit, frontier, wary = 324 cr).

## #15 Pre-commit prose linter

`tools/prose_lint.py` ships now (standalone, no model call): lexicon
rules for Force-not-magic, Vader label, Nira canon (CIV003, yellow
Twi'lek), PC speech, Low Choir/Ear's Temple routing, Aegis Accord name,
corruption-as-label, and AI-calculation phrasing; context rules for dead
speaker, unowned item, and unstamped credit amounts take engine-supplied
context (dead list, custody, stamped amounts) — the AI's numbers are
checked against engine stamps, never trusted. 24-case fixture corpus
(15 fail / 9 pass) runs via `--self-test` and the validator. Retries
become targeted (rule id + span); policy prohibitions can shrink once
the hook is wired.

Wiring (ChatGPT): call before commit in both hosts; return findings as
the repair request. Acceptance: corpus passes; a stamped-amount mismatch
is rejected with `unstamped_number`.

## #16 Social vocabulary + auto-derivation

20 observe codes and 16 goals (first 8 join existing GOALS/intent values
verbatim) constrain free social codes. Auto-derivation: witnesses from
scene presence (host confirms exceptions only), promise settlement from
mission objective completion/clock, disposition from event code, goal
reaction from the table. Host picks codes; engine derives the rest.

Wiring (ChatGPT): `tools/social.py` validates codes/goals against the
vocabulary (token shape already enforced); derivation beside `advance()`.

## #18 Host instruction-diet manifest

9 call types → which docs/sections to read, which to skip, and why.
Procedure docs teach workflow; numbers arrive derived in the brief, so
the host stops re-reading ~53k tokens of docs to re-derive state.

Wiring (ChatGPT/host): manifest consulted at session start per call
type; no code change required to start using it.

## Brief derived totals + prompt guard

`brief_derived.must_carry` lists the derived totals every brief must
carry (bands, countdowns, stamped bounty/balance/prices, tier +
points-to-next + discount, class + review date);
`must_not_carry` lists raw inputs the AI would otherwise recompute from.
Validator `state.prompt_guard` scans narrator/host policy strings for
forbidden asks ("calculate", "estimate the price", "work out the
bounty", …) and checks the golden brief carries results, not inputs.
Faction standing tier/threshold/discount already compute in
`tools/factions.py` TIERS — the flag is surfacing them derived, which
Batch B brief v2 also touches; coordinate there, don't duplicate.

## Token impact (measured vs estimate)

| Item | Impact | Basis |
|---|---|---|
| #8 disposition band+callback vs prose memory | saves est. 200–500 tok/turn context | Estimate (scan) |
| #10/#11 records vs AI-carried state | fewer contradictions; countdowns/balances derived, not re-derived | Estimate |
| #13 cards in folder path | spends ~200 tok/scene, replaces improvisation | Estimate (scan) |
| #14 injection | spends ~120 tok/scene | Estimate |
| #15 linter | policy prohibitions shrink est. 100–250 tok/call once wired; targeted retries | Estimate (scan) |
| #16 social vocab/derivation | saves est. 200–600 host tok/turn social-heavy | Estimate (scan) |
| #18 manifest | subset of ~53k tok docs per session avoided | Estimate (scan) |
| Fixture size | 59,329 chars on disk, 0 tok/call until wired (not bundled, not in prompts) | Measured |

## Decisions for Nathan

1. Bounty/debt/price/recovery numbers are calibration anchored to
   existing constants (aegis classes, consumable tiers, STOCK band), not
   canon — tune before wiring stamps money to them.
2. Repeat-diminishing disposition (7-day window) is new behaviour;
   confirm or simplify to flat deltas.
3. Minor-actor stubs deliberately carry no names/stats; engine naming
   at spawn keeps identity compiler-owned.
