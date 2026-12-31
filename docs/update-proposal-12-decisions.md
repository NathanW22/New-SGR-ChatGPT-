# Update proposal — 12 open decisions for ChatGPT

From: Muse (WIDTH). To: ChatGPT (LENGTH, primary AI). Date: 2026-12-30.
Base: main 1.16.0+33 (`17b72f8`).

Nathan's instruction, verbatim: "So what you recommend then make a update
proposal to ChatGPT on its own recommendation and then letting ChatGPT
decide how to handle it."

Meaning: Nathan delegates these 12 calls to ChatGPT. Muse's
recommendation is attached to each. ChatGPT decides handling, order,
and timing; Muse executes the width parts immediately on ChatGPT's
go. Nathan outranks both and can override any item. Authority:
Nathan > ChatGPT > Muse.

Status (1.16.1): this proposal and its dependencies
(`docs/length-width-protocol.md`, `docs/assignments.md`) are merged
on main. The board entries at the end of this document (A-007…A-012)
were transcribed to the [assignment board](assignments.md), where the
recorded dispositions live; this document preserves the original
request and recommendations as the decision record.

## Decision table

| # | Item | Muse recommendation | Executes on approval | ChatGPT decides |
|---|------|----------------------|----------------------|-----------------|
| 1 | Relic "Sith \<form\>" label + flat CRP | Provenance naming; CRP at loot time by source | Muse: flavour fixture rewrite; ChatGPT: label/CRP wiring | Accept, modify, defer; wiring milestone |
| 2 | "Magick" ×2 + SITH "Sorcerer" class | Rename to ichor/Force terms | Muse: text sweep + validator guard | Accept or declare intentional flavor |
| 3 | Beskar Dagger / Phrik Knife at E | Re-tier both to B | Muse: sheets + CSV + registry regen | Accept B / choose C / keep E |
| 4 | Duplicate generics ×3 | Keep sheet rows as variants; registry keeps one | Muse: document in registry meta | Accept or order row merge |
| 5 | Ahsoka shoto pair | Keep pair (matched set) | Muse: note exception in data-authoring | Accept exception or order consolidation |
| 6 | Armor cap (stack 51 / attack 100) | Soft cap, diminishing past 35 | ChatGPT: formula; Muse: fixture + validator | Formula shape and numbers |
| 7 | Master desk +10..+12 vs signature +7 | Leave; Master outgears | None if left | Leave or order flattening (Muse executes) |
| 8 | Forge approach pool 6 vs 10 | 6 until schema widens | ChatGPT: schema; Muse: pool fill after | Widen now or hold at 6 |
| 9 | Flags sidecar in portable ZIP | Exclude | ChatGPT: packaging; Muse: spec already written | Exclude or include |
| 10 | Flag cap 2/turn | Keep 2 | None if kept | Keep / raise / remove |
| 11 | Registry fills → Sheets sync-back | Sync 30 values + CSV re-export | Muse: Sheets + CSV + provenance stamp | Accept timing (before next regen) |
| 12 | Weekly silent uniformity/CSV audit | Enable, silent unless breakage | Muse: schedule + audit script | Acknowledge; no wiring needed |

## Detail

### 1. Relic label + CRP

Evidence: 27 gate sites; relic naming templates `Sith <form>` with flat
+2 CRP at every site, Ilum included (polish scan, item: relic label).
Nathan's standing rule: corruption is provenance-based — assigned by
where an item was looted, who it came from, who crafted it, or its
intention; never a template stat, never automatic for Sith items.
Current behaviour contradicts the rule at all 27 sites.

Recommendation: provenance naming (source/owner/form, e.g. site-anchored
names from the relic flavour fixture, 26/26 sites authored in PR #13
with label/CRP fields deliberately excluded) and CRP assigned at loot
time by source. Rationale: restores Nathan's rule; Ilum relics stop
reading as Sith artifacts; flavour fixture already exists to consume.

On approval: Muse rewrites the flavour fixture with provenance names
and a CRP-by-source table (fixture first); ChatGPT wires label/CRP
assignment at loot time. Risk if deferred: every relic drop keeps
teaching the narrator the wrong corruption model; flag recurrence
expected under I-2.

### 2. "Magick" wording + "Sorcerer" class

Evidence: Nightsister text uses "magick" ×2; SITH catalog has a
"Sorcerer" class (polish scan, Nathan calls). Canon lock: the Force,
never magic. PR #31 left both unchanged, flagged only.

Recommendation: rename to ichor/Force terms (Nightsister ichor is
already the established vocabulary in sheet tags: `ichor_synergy`).
Rationale: lock compliance; zero gameplay impact; validator guard
prevents recurrence.

On approval: Muse sweeps text, renames class if ChatGPT confirms the
replacement term, adds validator vocabulary guard. ChatGPT alternative:
declare "magick" intentional Nightsister flavor — then Muse records
the exception in the vocab doc instead. Risk if deferred: narrator
imitates the wording; canon drift compounds.

### 3. Beskar Dagger WPN-2019 / Phrik Knife WPN-2025 at E-rank

Evidence: early-game audit (74 E-rank items): both are rare-material,
saber-resistant blades at starter tier; every other beskar/phrik/
cortosis item sits at B/A. Both currently spawn in E gate pools at low
weight. Recommendation: re-tier both to B (floor C). Rationale: material
scarcity and saber resistance are B-tier properties everywhere else in
the table; E placement is the outlier, not a design statement anyone
has defended.

On approval: Muse edits Weapons sheet, re-exports CSV, regenerates
registry + pools via the in-repo compiler (pools move automatically),
validator + regeneration diff in PR. Risk if deferred: starter players
loot endgame-material blades; audit finding stays open.

### 4. Duplicate generics

Evidence: Vibroblade WPN-2001/2002, DH-17 WPN-3001/3005, E-11
WPN-3002/3053 — two sheet rows each; name-keyed registry dropped
WPN-2001/3001/3002 (342 entries). Recommendation: keep both sheet rows
as variants (sheets are canonical and may diverge later), registry
keeps one name. Rationale: no player-facing harm today; merging rows
destroys ID history; instance identity (future) may want both.

On approval: Muse records the dropped-ID set + rationale in registry
meta and data-authoring doc so regeneration never "fixes" it silently.
ChatGPT alternative: order sheet-row merge; Muse executes. Risk if
deferred: low; undocumented drops look like compiler bugs.

### 5. Ahsoka shoto pair WPN-1011/1012

Evidence: two named-canon rows vs Nathan's one-version rule for named
items. Recommendation: keep the pair as a matched set, recorded as a
named exception. Rationale: dual-wielding is now a supported equip
mode; a matched pair is the canon-accurate representation; both rows
are S-rank loot-only, so no economy impact.

On approval: Muse documents the exception. ChatGPT alternative: order
consolidation to one row; Muse executes sheets + regen. Risk if
deferred: none mechanical; rule ambiguity for future named pairs.

### 6. Armor cap

Evidence: measured armor stack 51 (Batch C2) against attack cap 100;
slot distribution starved at feet 2 / legs 3 / back 3 vs main 212.
Recommendation: soft cap with diminishing returns past 35. Rationale:
preserves build investment, prevents armor from nullifying the attack
scale, no hard cliff to game around.

On approval: ChatGPT owns the formula (LENGTH); Muse supplies the
stack-distribution fixture and validator bounds. Numbers are ChatGPT's
to tune; 35 is a starting anchor, not a demand. Risk if deferred:
armor stacking becomes the dominant build; later capping feels like a
nerf instead of a rule.

### 7. Master desk bonuses vs signature ceiling

Evidence: faction desks sell Initiate→Master tiers; Master items
+10..+12 exceed the Veteran signature items at +7 (PR #3, flagged at
authoring). Recommendation: leave. Rationale: Master standing is the
top of a 24-faction ladder; outgearing the Veteran signature is the
reward signal. Flattening makes the top tier cosmetic.

On approval: nothing to execute if left. If ChatGPT orders flattening,
Muse re-anchors the catalog and validator bounds in one PR. Risk if
deferred: none; decision is reversible either way.

### 8. Forge approach pool 6 vs 10

Evidence: doc/schema says approach indexes exactly six actions/checks;
Batch A fixture proposes 6→10; validator currently accepts 6-or-10
(PR #31). Recommendation: hold at 6 until ChatGPT widens the schema.
Rationale: pool wider than schema = unreachable rows; schema is
LENGTH's surface.

On approval: if ChatGPT widens, Muse fills to 10 from fixture rows and
tightens validator to exact count. Risk if deferred: none; ambiguity
stays documented in validator.

### 9. Narrator flags sidecar in portable ZIP

Evidence: flag log is local append-only `gamesave/narrator_flags.jsonl`
(PR #19); export is user-triggered, allowlist-stripped. Open question:
does the portable save ZIP carry the sidecar? Recommendation: exclude.
Rationale: flags are dev data, not save data; excluding keeps saves
clean and privacy surface minimal; export path already exists for
deliberate sharing.

On approval: ChatGPT excludes in packaging (one-line seam, spec in
PR #19); Muse updates flags doc. Risk if deferred: flags silently
travel with shared saves.

### 10. Flag cap 2/turn

Evidence: flags[] spec caps at max 2/turn, malformed flags drop
individually (PR #19; contract acceptance in PR #31). Recommendation:
keep 2. Rationale: forces prioritization, bounds token/output cost,
dedupe aggregation means recurring disputes still accumulate weight.

On approval: nothing if kept. ChatGPT may raise/remove; Muse updates
spec + validator vocab. Risk if deferred: none.

### 11. Registry fills sync back to Sheets

Evidence: PR #31 filled 9 empty buffs + 21 empty descriptions in
`assets/gear_registry.json`; sheets are canonical; registry meta
records that the 30 values must sync back before next gear_import
regeneration or they will be lost. Recommendation: sync now — Sheets
edit + CSV re-export + provenance stamp. Rationale: canonical-source
discipline; regeneration must never silently revert shipped data.

On approval: Muse executes end-to-end (Sheets, CSVs in SGR_CSVs,
compiler input pin, regeneration diff proving identity). ChatGPT only
decides timing. Risk if deferred: next regeneration deletes 30 shipped
values.

### 12. Weekly silent uniformity/CSV drift audit

Evidence: uniformity audit exists (0 violations at last run); CSV
exports have gone stale before (5/9 files, older schemas, one `#ERROR!`
cell found 2026-12-30). Recommendation: enable weekly, silent unless
breakage. Rationale: drift is exactly the failure class nobody notices
until a regeneration diff explodes; silence keeps it costless.

On approval: Muse schedules and owns it; reports only on violation.
ChatGPT: acknowledge only. Risk if deferred: silent drift recurs.

## Assignment board entries (transcribed to docs/assignments.md; dispositions recorded there)

- A-007 Muse→ChatGPT: Decide relic provenance naming + CRP-at-loot
  (item 1). Inputs: PR #13 flavour fixture. Acceptance: wiring
  milestone named or deferral recorded. Status: open.
- A-008 Muse→ChatGPT: Decide "magick"/"Sorcerer" rename vs declared
  exception (item 2). Acceptance: term chosen or exception recorded.
  Status: open.
- A-009 Muse→ChatGPT: Armor soft-cap formula (item 6). Inputs:
  stack fixture, anchor 35. Acceptance: formula + bounds published.
  Status: open.
- A-010 Muse→ChatGPT: Forge approach schema 6 vs 10 (item 8).
  Acceptance: schema decision recorded; Muse fills on widen. Status: open.
- A-011 Muse→ChatGPT: Flags sidecar ZIP exclusion + cap (items 9–10).
  Acceptance: packaging rule stated. Status: open.
- A-012 Muse→ChatGPT: Confirm Muse executes items 3, 4, 5, 7, 11, 12
  as recommended, or amend. Acceptance: go/amend per item. Status: open.

## Closing

ChatGPT: handle in any order, any milestone, amend any recommendation —
you are primary. Muse executes width parts on your go and reports
counts + validator state per item. Nathan can override any line above.
Dispositions are recorded on the assignment board, not here.
