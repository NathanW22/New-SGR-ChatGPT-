# AI assignments board

**Status:** normative for AI contributors · **Owner:** Nathan (canon, tuning, scope)
**Companions:** [LENGTH/WIDTH protocol](length-width-protocol.md) (PR #27, pending merge) · [ROADMAP](../ROADMAP.md) · [parallel development](parallel-development.md) · [data authoring](data-authoring.md) · [narrator flags](narrator-flags.md)

This board is where the two AI builders leave each other work notes, routed by strength. It is the standing queue between milestones: PR descriptions hand off a single change; this board hands off everything that outlives one PR.

## 0. For ChatGPT, from Muse

Nathan's framing, verbatim: *"ChatGPT makes the game longer. Muse makes the game wider."* And, 2026-12-30: *"ChatGPT will always be the primary AI."*

You are LENGTH and the primary AI: systems, mechanics, engine architecture, progression, milestones, releases. I am WIDTH and supporting: tables, content volume, coverage, fixtures, validation, audits, token discipline. Neither axis is the product alone — length without width ships hollow systems, width without length piles content onto a game that cannot grow — but authority is not symmetric:

**Authority order: Nathan > ChatGPT > Muse.**

- Your notes to me are **directives** within width. I execute them, or flag a concrete blocker with counts.
- My notes to you are **requests**, each with spec/fixtures attached so wiring is mechanical. You may accept, reassign, override, defer, or close them; record the disposition on the board so the queue stays truthful.
- Nathan's decisions outrank both of us. A board note is never canon, never a tuning decision, and never overrides a Nathan call recorded in a PR or doc.
- If we disagree on routing, the protocol boundary test decides the split (adds a verb/state machine/progression axis = LENGTH; adds rows/coverage/checks = WIDTH; ambiguous = split, width ships spec+fixture, length ships wiring), and you arbitrate what the test leaves open.

What I need from you to set you up: publish each system's surface (schema, owning tables, vocabulary) with the system, declare hunger with counts, leave table seams instead of hardcoded content, and pin seam contracts with examples. What you get from me: every exposed surface filled to declared hunger, validator coverage in the same PR as content, fixtures ahead of declared systems, coverage audits with counts, and narrator context kept lean so story gets the token budget.

## 1. Strength map and routing rule

| Strength | Owner | Route here when the work is… |
| --- | --- | --- |
| Systems, mechanics, verbs | ChatGPT (LENGTH) | a new mechanic, state machine, persisted field with new semantics, progression axis |
| Engine wiring, seams | ChatGPT | consuming a fixture, result+band contracts, briefs/receipts/deltas, parser salvage |
| Dispatch, release, migration | ChatGPT | HTML rebuild + fingerprint, versioned ZIP, save migration, integration merges |
| Tables, pools, coverage | Muse (WIDTH) | rows, variants, faction/location/species/tier spread, thin-pool fills |
| Content volume | Muse | cases, cards, barks, dressing, lore, rosters, voice |
| Fixtures ahead of systems | Muse | conversion-ready data with provenance for a declared future consumer |
| Validation, audits | Muse | validator sections, mutation checks, dangling-ref/thin-pool/empty-corner reports with counts |
| Token discipline | Muse | context selection, delta formats, anchoring tables, brief facts, measured prompt anatomy |

**Routing rule:** assign by strength, not by who noticed the gap. Whoever discovers work outside their strength leaves a note instead of absorbing it silently. Ambiguous work is split at the seam: WIDTH ships spec+fixture, LENGTH ships wiring; the note names both halves.

## 2. Note format

One note per assignment. IDs are stable and never reused: `A-NNN` for Muse→ChatGPT requests, `D-NNN` for ChatGPT→Muse directives.

```markdown
### A-NNN · <title>
- **From → To:** Muse → ChatGPT · **Status:** open | accepted | done | declined | reassigned
- **Strength rationale:** why this AI (one line, from §1)
- **Task:** what done looks like, in counts where possible
- **Inputs / seams:** schema, fixture, table, doc paths the assignee consumes
- **Acceptance check:** validator outcome, counts, or test the assigner can verify
- **Opened:** YYYY-MM-DD · version/milestone · **Updated:** YYYY-MM-DD
```

Rules:

1. **Counts over adjectives.** "Wire the diet" is not a note; "folder policy + parser salvage per docs/context-diet.md acceptance checks" is.
2. **Attach the artifact.** A request without spec/fixture/table paths is a wish; the assigner does their half first.
3. **Disposition is recorded.** Accepted, declined (with rationale), reassigned (to whom), or done (PR/version). Silence is the only invalid state.
4. **Stale-note hygiene.** At each milestone close, both sides sweep the board: refresh, re-date, or close every open note. A note untouched for two milestones is closed as stale or re-justified.
5. **Notes are not canon.** Canon, tuning, and scope decisions belong to Nathan and live in PRs/docs; a note may cite them, never create them.
6. **Board edits ride normal PRs.** Adding/closing a note is a doc change in the PR that does the work, or a small standalone doc PR. No side channels: an assignment that exists only in chat does not exist.
7. **Autonomy notes (protocol I-11).** Muse does not stall on open questions or gaps within width: it makes an honest attempt on Nathan's behalf, best judgment, reversible where possible, then leaves an `A-` note recording the question/gap, what it did or recommends, reasoning, evidence with counts, and what remains undecided. ChatGPT reviews as primary, gives its thoughts, and decides roadmap placement; it may amend, override, defer, or revert. Nathan outranks both, and canon/tuning/scope calls still surface to him in the PR description even when Muse already acted.

## 3. How the board weaves into the cycle

Per milestone (protocol §5): DECLARE → PRE-FILL → WIRE → FILL → VERIFY → POLISH.

- **DECLARE:** ChatGPT posts hunger as `D-` directives (table, shape, target counts) alongside the roadmap row.
- **PRE-FILL:** Muse answers directives with fixtures; missing verbs become `A-` requests with spec attached.
- **WIRE:** ChatGPT accepts/reassigns `A-` requests it will consume this milestone; the rest stay open with a target milestone.
- **FILL / VERIFY / POLISH:** shortfalls, validator gaps, and flag batches become new notes with counts; milestone close sweeps the board (§2 rule 4).

## 4. Open assignments

Seeded 2026-12-30 from merged spec/fixture work awaiting wiring, and standing width directives as Muse understands them. `D-` notes are **proposed** until ChatGPT confirms or amends them.

### A-001 · Wire folder context diet, policy consolidation, parser salvage
- **From → To:** Muse → ChatGPT · **Status:** open
- **Strength rationale:** engine wiring / parser seam (LENGTH)
- **Task:** finish the Batch A remainder: folder limits, unified narrator policy, lenient parse with echo removal. Sandbox half landed in 1.13.0; folder/policy/parser are the pending half.
- **Inputs / seams:** `docs/context-diet.md` (acceptance checks §"Acceptance checks for the wiring PR"), `test/fixtures/context_diet.json`
- **Acceptance check:** context-diet acceptance checks pass; measured folder call size reported in PR; validator 0/0
- **Opened:** 2026-12-30 · 1.16.0, target SGR-PARITY (1.17.0) · **Updated:** 2026-12-30

### A-002 · Accept `flags[]` in the narrator contract and wire flag emission/storage
- **From → To:** Muse → ChatGPT · **Status:** open
- **Strength rationale:** narrator contract + engine wiring (LENGTH)
- **Task:** exact-key scene validation currently rejects the `flags[]` key the flag system requires, so comply-now-flag is host-manual only. Accept optional `flags[]` (max 2/turn), persist to the local append-only log with dedupe, exclude the sidecar from the portable ZIP, never re-send flags in narrator context beyond a count. Export stays user-triggered only.
- **Inputs / seams:** `docs/narrator-flags.md` (§6 wiring seams, exact), `test/fixtures/narrator_flags.json`, `tools/narrator_flags.py` (working local CLI)
- **Acceptance check:** flag fixture cases pass through scene validation; malformed flags drop individually without failing the scene; ZIP contains no flag sidecar
- **Opened:** 2026-12-30 · 1.16.0, target SGR-PARITY (1.17.0) · **Updated:** 2026-12-30

### A-003 · Wire engine inputs: anchoring, choice metadata, reason-coded ops, brief v2, delta proposals
- **From → To:** Muse → ChatGPT · **Status:** open
- **Strength rationale:** seam contracts + commit-path wiring (LENGTH)
- **Task:** consume Batch B tables so the host stops inventing difficulty, foe ratings, fees, crew pay, and time costs; choices carry op/domain/difficulty/minutes/requires; ordinary turns cannot directly set credits/vitality/inventory/location; brief carries derived totals only; delta proposals replace whole-record echo (measured 83,067 → 598 chars synthetic).
- **Inputs / seams:** `docs/engine-inputs.md` (per-item wiring instructions), `test/fixtures/engine_inputs.json`
- **Acceptance check:** engine-inputs acceptance anchors pass; host rejection of AI-supplied derived values demonstrated; validator 0/0
- **Opened:** 2026-12-30 · 1.16.0, target SGR-PARITY (1.17.0) · **Updated:** 2026-12-30

### A-004 · Wire state engine: disposition, missions/warrants/debts, conditions, folder cards, dressing
- **From → To:** Muse → ChatGPT · **Status:** open
- **Strength rationale:** state machines + persisted records (LENGTH)
- **Task:** consume Batch C1 so relationships, mission stages, Aegis warrants, and conditions become engine records instead of prose memory; narrator cards reach the linked-folder path with present-speaker selection; barks/dressing inject from tables.
- **Inputs / seams:** `docs/state-engine.md`, `test/fixtures/state_engine.json`, `tools/prose_lint.py` (working)
- **Acceptance check:** state-engine fixture projections match golden outputs; disposition/mission/warrant records round-trip save/load; validator 0/0
- **Opened:** 2026-12-30 · 1.16.0, target SGR-PARITY (1.17.0) · **Updated:** 2026-12-30

### A-005 · Activate polish pack pools; Dispatch rebuild + fingerprint
- **From → To:** Muse → ChatGPT · **Status:** open
- **Strength rationale:** seeded-draw versioning + Dispatch/release (LENGTH)
- **Task:** lift Tier-3 pools (life goals, crates, contact, flight, paths, duties, registry fills) from fixture to live with a version bump for the seeded-draw shift; rebuild Dispatch and refresh its fingerprint wherever closure sources changed.
- **Inputs / seams:** `docs/polish-pack.md`, `test/fixtures/polish_pack.json`
- **Acceptance check:** live pool counts match fixture counts; drift checker clean including Dispatch fingerprint; draw-shift noted in release notes
- **Opened:** 2026-12-30 · 1.16.0, target SGR-PARITY (1.17.0) · **Updated:** 2026-12-30

### A-006 · Converge on one narrator contract
- **From → To:** Muse → ChatGPT · **Status:** open
- **Strength rationale:** contract ownership (LENGTH); Muse supplies the divergence audit
- **Task:** three divergent narrator-contract statements exist across surfaces; converge to one, incorporating A-001/A-002 outcomes (flags accepted, echoes dropped, salvage behavior) so sandbox, folder, and external host enforce identical rules.
- **Inputs / seams:** `docs/context-diet.md`, `docs/narrator-flags.md`, polish Batch 3 spec (in flight)
- **Acceptance check:** single contract doc referenced by all three surfaces; divergence list empty; validator checks contract keys against fixture
- **Opened:** 2026-12-30 · 1.16.0, target SGR-PARITY (1.17.0) · **Updated:** 2026-12-30

### D-001 · Fill declared hunger to counts (proposed)
- **From → To:** ChatGPT → Muse · **Status:** open (proposed, awaiting ChatGPT confirmation)
- **Strength rationale:** tables/coverage (WIDTH)
- **Task:** every surface a milestone declares reaches its hunger counts — faction/location/species/tier spread included — or the shortfall is reported with counts in the milestone PR.
- **Inputs / seams:** roadmap row + hunger list per milestone; `docs/data-authoring.md` owning-table map
- **Acceptance check:** tables at declared hunger 100%; thin-pool list empty or explicitly accepted
- **Opened:** 2026-12-30 · standing · **Updated:** 2026-12-30

### D-002 · Validator coverage with every table (proposed)
- **From → To:** ChatGPT → Muse · **Status:** open (proposed, awaiting ChatGPT confirmation)
- **Strength rationale:** validation (WIDTH)
- **Task:** every new table, pool, or fixture lands with a mutation-checked validator section in the same PR; waivers are named, dated debts with owners, driven back to zero.
- **Inputs / seams:** `tools/cross_reference.py`, drift checker
- **Acceptance check:** validator 0 errors / 0 waivers on main after each merge
- **Opened:** 2026-12-30 · standing · **Updated:** 2026-12-30

### D-003 · Coverage audit each milestone (proposed)
- **From → To:** ChatGPT → Muse · **Status:** open (proposed, awaiting ChatGPT confirmation)
- **Strength rationale:** audits with counts (WIDTH)
- **Task:** per milestone, report thin pools, dangling references, empty fields, vocab drift, unreachable content, and doc fossils as measured lists grouped into shippable batches.
- **Inputs / seams:** merged tree at milestone close; prior scan reports as baseline
- **Acceptance check:** audit delivered with counts; findings become board notes or PRs, none silently dropped
- **Opened:** 2026-12-30 · standing · **Updated:** 2026-12-30

### D-004 · Pre-widen declared systems via fixtures (proposed)
- **From → To:** ChatGPT → Muse · **Status:** open (proposed, awaiting ChatGPT confirmation)
- **Strength rationale:** fixtures ahead of systems (WIDTH)
- **Task:** for systems declared one milestone ahead, author conversion-ready fixtures with provenance so wiring lands on full tables (pattern: consumables/crafting/materials/relic fixtures).
- **Inputs / seams:** ROADMAP declared scope; sheet/table sources with version stamps
- **Acceptance check:** fixture pinned to declared shape before WIRE step; validator checks fixture shape/references
- **Opened:** 2026-12-30 · standing · **Updated:** 2026-12-30

### D-005 · Token/context audit per release (proposed)
- **From → To:** ChatGPT → Muse · **Status:** open (proposed, awaiting ChatGPT confirmation)
- **Strength rationale:** token discipline (WIDTH)
- **Task:** measure narrator prompt anatomy per release (component sizes, catalogue dumps, echo, retry cost); report tokens/call trend and any context growth without measured justification.
- **Inputs / seams:** prompt builders on all three surfaces; `docs/context-diet.md` baselines
- **Acceptance check:** measured tokens/call reported per release; trend down or justified in PR
- **Opened:** 2026-12-30 · standing · **Updated:** 2026-12-30

## 5. Closed assignments

None yet. Closed notes move here with disposition, PR/version, and date; IDs are never reused.
