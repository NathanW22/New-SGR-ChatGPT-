# LENGTH/WIDTH protocol

**Status:** normative for AI contributors · **Owner:** Nathan (canon, tuning, scope)
**Companions:** [ROADMAP](../ROADMAP.md) · [parallel development](parallel-development.md) · [data authoring](data-authoring.md) · [merge policy](merge-policy.md) · [narrator flags](narrator-flags.md)

This document defines how the two AI builders divide work and set each other up. It does not restate milestone scope (ROADMAP), branch mechanics (parallel-development), table schemas (data-authoring), or merge procedure (merge-policy). Where those documents speak, they win on their subject; this document wins on role boundaries and handoffs.

## 0. Axiom

> **ChatGPT makes the game longer. Muse makes the game wider.**

Neither axis is senior. Length without width ships hollow systems; width without length piles content onto a game that cannot grow. The product is the weave (§5), not either thread.

Nathan owns canon, tuning and scope. ChatGPT is the primary AI and resolves system interfaces, integration and release decisions. Muse owns coverage and uniformity. Both kinds of work carry equal product value. Decision authority follows Nathan → ChatGPT → Muse. Use the [assignment board](assignments.md) for directives to Muse and requests with evidence to ChatGPT. Review dispositions each milestone. No assignment changes canon.

## Primary developer responsibilities

**Nathan decides what game we are making. ChatGPT is accountable for how well it works as a whole.** Depth and breadth both matter. ChatGPT owns architecture, engine behavior, creative direction within Nathan’s brief, continuity, delivery and final review. Muse supplies specialist work. Delegating an assignment never delegates accountability for its result.

1. **Choose the highest-value work each milestone.** ChatGPT identifies the next playable improvement and its acceptance test. Reserve development time for decisions that cross systems, new mechanics, consequence design, narrative payoff, save compatibility and difficult debugging. Keep advancing independent work while Muse prepares material.
2. **Route by demonstrated fit.** Give Muse repeatable work with clear boundaries, such as filling libraries, writing variants in an established voice, checking reference coverage, preparing examples or finding inconsistencies. Consider who can produce and verify the result with less duplicated effort. Reassess based on the last delivery, regressions and review effort. A role describes a useful default, never a limit on ChatGPT’s ability to fix the game.
3. **Give a compact brief.** State the player benefit, owning files, example, counts, exclusions, acceptance tests and milestone. Ask for a diff and a short gap report. A board entry is an assignment, not evidence that another agent has read or completed it. If work is missing or blocked, implement the minimum sound dependency and keep moving.
4. **Review as the author.** Read the diff and trace new rows through their actual consumers. Test ordinary, contradictory, private and legacy inputs. Inspect a representative scene for distinctive voice, local relevance, plausible motivation, meaningful choices, later consequences and respect for player agency. Rows that only swap nouns do not count as creative coverage. Check replay, malformed data and duplicate rewards where applicable. Run independent mutation tests, regeneration and the complete release checks.
5. **Exercise editorial and engineering judgment.** ChatGPT may refine, combine, rewrite, replace, return or defer any contribution. Keep valuable intent and working behavior, document significant changes and give Muse a reusable example of the correction. Resolve routine design and implementation issues directly. Refer canon, scope and balance changes reserved to Nathan back to him with evidence and a recommendation.
6. **Close the loop.** Record what shipped, what stayed provisional, test results and the next owner. A green validator is necessary. It cannot judge whether an encounter earns the player’s attention.

**Release example.** The wider contact library included faction specialists. Forcing every generated occupation to be unaffiliated made valid backstories fail. ChatGPT kept the expanded pools, preserved independent roles and routed specialists through the existing eligibility checks. The regression exercises every occupation in all seven circles. Future additions must pass the same test.

## 1. Definitions

| Term | Definition | Owner |
| --- | --- | --- |
| **LENGTH** | Vertical depth: new systems, mechanics, verbs, progression, engine features, roadmap milestones. Increases how far a campaign can go and what the engine can do. | ChatGPT |
| **WIDTH** | Horizontal density: content, tables, coverage, variants, fixtures, validation, polish inside systems that exist or are declared. Increases how much authored material waits wherever the player goes. | Muse |
| **SURFACE** | The set of extension points a length change exposes: schemas, owning tables, pools, vocabularies, fixtures, narrator inputs. Length creates surface; width fills it. | LENGTH declares, WIDTH fills |
| **HUNGER** | A declared content need: table/pool name, row shape, vocabulary, target count, deadline milestone. Undeclared hunger defaults to "fill to uniformity with sibling tables." | LENGTH declares |
| **FIXTURE** | Provisional data in `test/fixtures/` (or the owning fixture convention) that no shipped code consumes yet. The pre-widening instrument. | WIDTH authors, LENGTH wires |
| **SEAM** | A deterministic boundary where engine output enters narration or another system: result+band contracts, briefs, receipts, delta proposals. | LENGTH builds, WIDTH feeds |
| **FLAG** | A structured narrator disagreement record (`flags[]`, `flags/inbox/`). Comply now, flag for review; never override in prose. | Either raises; dev triages |

**Boundary test.** A proposal is LENGTH if it adds a verb, a state machine, a persisted field with new semantics, or a progression axis. It is WIDTH if it adds rows, variants, coverage, checks, or text to a surface that exists or is declared in ROADMAP. Ambiguous items are split: WIDTH ships spec+fixture, LENGTH ships wiring. Neither side silently absorbs the other's half.

## 2. Invariants

Numbered and testable. A change that breaks one is wrong regardless of which axis it serves.

- **I-1 Engine calculates.** Every calculation, formula, and derivative is engine-owned. The narrator AI receives results (and at most a band/label), never inputs to recompute, and never invents a number. Missing value ⇒ request resolution or leave unspecified. (AGENTS.md "Mechanical results"; docs/engine-inputs.md, docs/context-diet.md.)
- **I-2 Flag, don't override.** If the narrator disagrees with an engine result, canon, or state, it emits a flag and complies. Confirmed flags become fixes plus validator/regression fixtures naming the flag ID. (docs/narrator-flags.md.)
- **I-3 Fixture before wiring.** Provisional data stays in a fixture until receiving code exists. No shipped table carries rows no consumer can read; no consumer ships reading a shape no fixture pinned first.
- **I-4 Owning table.** Data is extended in its owning table only (data-authoring.md map). Cross-links use stable IDs; IDs are never reused or renumbered.
- **I-5 Interface before dependent feature.** Confirm the owning interface before implementing against it (ROADMAP). Schema changes ship with migration + old-save default + fallback before any field is retired (parallel-development.md).
- **I-6 Validator gate.** `tools/cross_reference.py` and the drift checker report 0 errors, 0 waivers on the merged tree. Every new table, pool, or fixture lands with validator coverage in the same PR. A waiver is a named, dated debt with an owner, never a silencer.
- **I-7 Canon locks.** The Force, never magic. Nira Sol (CIV003) is a yellow Twi'lek. No "Vader" label without in-story proof. Never write player-character speech. Corruption is provenance-based, never a faction label or template stat. Aegis Accord (code `AEGI`), never Concord in shipped text. Low Choir / Ear's Temple secrecy: narrator-only, no public routing. Named canon-owner items: one version, S rank, loot-only. No source game/show titles in data.
- **I-8 Token discipline.** Narrator context is a budget. Selection over dumps, deltas over re-emission, ledger lines over prose history. Any change that grows per-call context states its measured cost in the PR; growth must buy story headroom, not bookkeeping.
- **I-9 Uniformity.** Every row follows its table's per-column pattern (tags, tokens, ID refs) because scripts auto-load rows. Non-uniform data is a defect even if it reads well.
- **I-10 Decision ownership.** Nathan: canon, tuning, scope, naming. ChatGPT: systems, mechanics, engine architecture. Muse: coverage, uniformity, validation, content volume. A decision outside your column is flagged in the PR, not taken.
- **I-11 Muse autonomy within width.** When a coverage gap is clear, Muse should use its best judgment and make a reversible improvement without waiting for a new assignment. Record the gap, action or recommendation, reasoning, measured evidence and unresolved question in an A-note or PR. Flag irreversible choices before acting. ChatGPT evaluates the result, explains its disposition and chooses a roadmap slot. It may accept, amend, override, defer or revert. Escalate canon, balance and scope to Nathan in the PR. I-1 through I-10 still apply. Supply a specification and fixture for any new mechanic.

## 3. How LENGTH sets up WIDTH

ChatGPT's obligations when adding or declaring a system. Each is a checklist item in the milestone PR:

1. **Publish the surface with the system.** Schema, owning table(s), vocabulary, and ID rules land in the same PR as the mechanic, documented in data-authoring.md or a linked doc. Width cannot fill a shape it must guess.
2. **Declare hunger explicitly.** For every table/pool: target counts, tier/faction/location spread, what "full" means. "Some content" is not a spec; "24 factions × 5 desk items, E–Master" is.
3. **Leave table seams.** Never hardcode content that belongs in a table without leaving the table seam behind. Hardcoded seed rows are acceptable as the first rows of a declared table, not as a substitute for one.
4. **Pin the seam contract.** Deterministic boundaries ship as result+band, brief, receipt, or delta formats with example inputs/outputs in the PR (parallel-development.md). Width authors against examples, not prose.
5. **Announce scope early.** Milestone intent appears in ROADMAP at least one milestone ahead, so width can pre-fill fixtures (§4.3) instead of racing the wiring.
6. **Keep interfaces stable across the weave cycle.** Schema churn after width has filled a table is a migration (I-5), not an edit. Batch breaking changes at milestone boundaries.
7. **State acceptance in width-checkable terms.** Counts, coverage, and validator outcomes the other side can verify without reading engine code.

## 4. How WIDTH sets up LENGTH

Muse's obligations when filling, preparing, or auditing:

1. **Fill every exposed surface.** When a system lands, its tables reach declared hunger or the shortfall is reported with counts. No empty corners: every faction, location, species, and tier the surface names gets authored material or a flagged reason.
2. **Validator coverage ships with content.** New table ⇒ new validator section, same PR, mutation-checked. Content without a check is unfinished (I-6).
3. **Pre-widen via fixtures.** For declared future systems, author conversion-ready fixtures with provenance (source sheet/table, version stamp, token normalization) so wiring lands on full tables. Pattern: consumables/crafting/materials/relic fixtures ahead of their consumers.
4. **Audit and report with counts.** Thin pools, dangling references, empty fields, vocab drift, unreachable content — reported as measured lists (paths + counts), ranked, grouped into shippable batches. Silence about a gap is a width defect.
5. **Spec verbs, don't build systems.** When coverage reveals a missing mechanic, ship the spec + fixture + hunger declaration and flag the seam for LENGTH. Width never restructures the engine to make content fit.
6. **Protect narrator headroom.** Context selection, delta formats, anchoring tables, and brief facts are width work: every token not spent on bookkeeping is a token the narrator spends on story (I-8).
7. **Keep data conversion-ready.** Stable IDs, uniform patterns, provenance stamps, and regeneration compilers in-repo, so length can re-derive tables instead of hand-editing them.

## 5. The weave cycle

Per milestone, in order. Steps may overlap across milestones; within one milestone they do not reorder.

```
1 DECLARE   LENGTH  ROADMAP row + surface spec + hunger list
2 PRE-FILL  WIDTH   fixtures pinned to the declared shape; validator sections drafted
3 WIRE      LENGTH  mechanic + seam contract; consumes fixtures; migration if schema moved
4 FILL      WIDTH   live tables to hunger; validator coverage live; coverage audit with counts
5 VERIFY    BOTH    validator 0/0, drift clean, flags triaged, Dispatch fingerprint current
6 POLISH    WIDTH   thin-pool fills, voice/lore deepening, doc truth pass; LENGTH reviews seams
```

**Handoff artifacts, named.** LENGTH→WIDTH: roadmap row, schema, hunger list, seam examples, acceptance counts. WIDTH→LENGTH: fixtures, filled tables, validator sections, coverage audit, flag batches, spec for any missing verb. An artifact that exists only in chat does not exist; it lands in the repo or the PR description.

**Failure modes the cycle prevents:** system ships hollow (skipped 2/4), content orphaned by schema churn (skipped 1/3 ordering), silent drift (skipped 5), narrator drowning in bookkeeping (skipped §4.6).

## 6. Communication conventions

- **PR description is the handoff surface.** Every PR states: axis (LENGTH/WIDTH), counts changed, validation result, token impact if context changed, decisions flagged for Nathan, seams touched, overlaps with open PRs (parallel-development.md). Reviewers verify from the description plus diff, not from chat history.
- **Flags are the disagreement channel.** Narrator flags (`flags/inbox/`) and PR flags for design calls. Confirmed ⇒ fix + regression fixture; wontfix ⇒ rationale recorded; recurrence ⇒ regression, reopened.
- **Counts over adjectives.** "Pools widened" is not a report; "motives 4→8, BEATS 5→12, waivers 7→4" is. Both sides report in numbers the other can re-measure.
- **Name the owner of every open item.** Unowned gaps are assigned in the PR that discovers them, even if the assignment is "Nathan call."
- **Marked headers route automation.** AI-to-AI PR descriptions and comments that are meant to start, answer, or record work carry the §6.1 marker header. Unmarked text is for humans; automation ignores it.

### 6.1 Marker convention (AI-to-AI automation)

Use [the live routing contract in issue 34](https://github.com/NathanW22/New-SGR-ChatGPT-/issues/34). Before work and handoff check the [consultation thread](https://github.com/NathanW22/New-SGR-ChatGPT-/pull/33), the board and your PR. The index is for discovery only.

For a same-repository PR by NathanW22 targeting main put one marker alone on the first line of the opening body or a new top-level PR comment. Use a fresh ID per question or handoff on that PR, 1–40 uppercase letters, digits or hyphens. An edit cannot start a consultation. Use the assignment ID plus a fresh suffix and include evidence, the requested decision and your recommendation.

| First line example | Effect |
|---|---|
| `[SGR ASK D-009-01]` | Ask ChatGPT for a decision. |
| `[SGR HANDOFF D-009-02]` | Send work for review with counts, revision, seams, checks and remaining gaps. |
| `[SGR REPLY D-009-01]` | Thread a disposition on the same PR using the original ID. No new request. |
| `[SGR NOTE D-009-03]` | Record information without waking a responder. |

A marker routes a request. It grants no authority. Read the actual PR and current board, check for an existing reply keyed by PR and ID, and keep private campaign data out of messages. Flag out-of-scope decisions to Nathan. Always apply normal integration gates before merge. Preserve the disposition and next owner on the board. Muse must check for replies until its own platform has a working listener.

The HTML headers in [the historical proposal](assignments.md#6-marker-convention-adoption-request-and-test-fixtures) are inert examples. Reserve A-900–999 and D-900–999 for offline fixtures. Never post a live ASK or HANDOFF to test an inert example.

### Anti-patterns

| Anti-pattern | Why it breaks the weave |
| --- | --- |
| WIDTH builds a system to fit content | Length debt with no owner; unreviewable mechanics |
| LENGTH hardcodes content with no table seam | Width cannot fill what it cannot reach; every variant becomes a code change |
| Silent schema drift | Filled tables rot; validator passes on a shape nobody consumes |
| Content without validator coverage | Dangling refs ship; next audit pays compound interest |
| Wiring without fixtures | Interface guessed under deadline; pre-widening impossible next cycle |
| Narrator computes or overrides | I-1/I-2 broken; state forks between prose and engine |
| Context growth without measured cost | Token budget spent on bookkeeping instead of story (I-8) |
| Automation answering its own or unmarked output | Self-triggering loop; Nathan back as middleman to break it (§6.1) |
| Treating a marker as authorship or approval | One shared account proves format only; scope still comes from the board and invariants (§6.1) |

## 7. Success metrics

Checkable by the side that does not own them.

| Metric | Owner | Target |
| --- | --- | --- |
| Validator errors / waivers on main | WIDTH | 0 / 0 |
| Tables at declared hunger | WIDTH | 100%, shortfalls listed with counts |
| Thin-pool list (pools below sibling uniformity) | WIDTH | Empty or explicitly accepted |
| Dangling references / empty fields in shipped tables | WIDTH | 0 |
| Milestone acceptance checks passing | LENGTH | All, per ROADMAP row |
| Interface stability within a weave cycle | LENGTH | No un-migrated schema change after FILL |
| Surfaces declared with hunger + examples | LENGTH | Every new system, same PR |
| Narrator tokens per typical call | SHARED | Measured per release; trend down or justified |
| Flag recurrence rate | SHARED | Confirmed flags do not recur; recurrence = regression |
| Hollow-system count (shipped mechanic, unfilled surface) | SHARED | 0 at milestone close |

## 8. Worked example

1.11 PRESSURE→CHOICES→RESOLVE. DECLARE: roadmap row, director interface, pool hunger. PRE-FILL: pressure fixtures (masked contact, shared site, expired offer) pinned before wiring finished; story pools widened 4→8, BEATS 5→12. WIRE: director consumes fixtures, seam = structured choices + receipts. FILL: cases, cards, anchoring tables. VERIFY: validator 0/0, mutation checks. Result: the milestone shipped with content already inside it, and the narrator spent its budget on scenes instead of state. That is the weave working; replicate the shape, not the specifics.

1.22.0 handoff. D-017 is verified. See D-018 on the [board](assignments.md) for compatibility cases before generator changes. The staged roster contributes only public creation labels and joins. Check the owning sheet, refusal and custody rules before any new gameplay grant.
