# Width skill · Complete content in voice

Use this for seed completion, roster expansion, story-bank authoring, faction
catalogs, narrator cards, lore deepening, barks/dressing, and any fill where
the schema exists but the corners are empty.

This is the method behind seed completion (129 `key_traits` and 125 `loc_id`
values filled, Nira Sol added as CIV003), faction completion (30 NPCs, kits
24/24), the story bank (6 → 24 cases), narrator cards (24 factions, 33
locations at first ship), and the Aegis Accord roster/gangs.

## Contract

- **Input:** owning table with empty/thin cells, sibling rows that establish
  voice and shape, lore that constrains placement, canon locks.
- **Output:** filled rows in the exact existing schema, coverage counts before
  and after, validator section, flagged judgment calls.
- **Never:** invent canon to fill a cell, renumber or reuse IDs, write player
  character speech, label anyone Vader without in-story proof, route players
  to secret locations through public text, or let a fill contradict the row's
  existing fields.

## Method

1. **Count the emptiness first.** Empty fields by column, residents by
   location, cases by faction/location, pool sizes by key. The count is the
   work order and the PR headline.
2. **Learn voice from siblings, not from genre.** Read the completed rows in
   the same table: sentence length, tense, specificity, what a trait/voice/
   lore note is allowed to claim. Match the table's register; a fill that
   sounds imported is a defect even if it is accurate.
3. **Place by lore, not by faction default.** The Low Choir lore capped the
   house at six named bodies; placing all eight FORB residents there was
   wrong even though the faction matched. Role text, location lore, and
   secrecy rules outrank faction convenience.
4. **Check references before renaming or randomizing.** Sable Quinn existed
   twice; the referenced one (lore roster + story case) kept the name, the
   unreferenced broker was regenerated with the NPC compiler's own method and
   pools. Identity changes follow the generator, not taste.
5. **Author to the consumer.** Story cases need environment reachability and
   actor resolution, not just good prose. Narrator cards need selection keys
   that exist. Catalog items need registered names and economy anchors.
   Read the consuming code's expectations before writing rows.
6. **Keep secrets secret in every surface.** Hidden locations/factions get
   narrator-only guidance, never public routing, door sentences, or
   discoverable labels in player-facing text. Check lore, cards, cases, and
   docs as separate surfaces.
7. **Flag judgment calls, fill the rest.** Species for the ARC trio, Corellia
   promotion, armor cap, relic naming: Nathan calls stay flagged. Everything
   mechanical — counts, joins, coverage, voice — gets finished without asking.
8. **Validate and mutation-check.** See
   [validator extension](width-validator-extension.md). Content PRs state
   coverage before/after and validator errors/waived.

## Patterns by surface

### Seed / roster rows

Full rows only: stable ID (faction code + number, never reused), name checked
against seed + catalog + story actors, species joined or reviewed, role,
`loc_id` from lore/role cues, `dialogue_voice` distinct from siblings,
`key_traits` consistent with faction/role/history. New residents at secret
locations only where lore permits; caps in lore are hard limits.

### Story cases

Exact existing schema and voice. Anchor to completed seed: named NPCs speak,
locations exist, faction pressure matches doctrine, evidence items resolve in
registry/catalog. Register lock keys, extend environment inference
specific-before-generic, give named actors a compiler-resolvable class/faction
bridge. Every case must be lockable at every authored location; test the
case × location matrix.

### Narrator cards

One card per faction and location, keyed by code/LOC ID. Faction cards carry
voice, values, tells, taboos; location cards carry atmosphere and secrecy
guidance. Selection is by scene location and present/speaking factions, never
wholesale append. Cards spend tokens deliberately (~200) to replace
improvisation; keep them dense.

### Catalogs, kits, pools

Registered names only, tier/price/bonus inside existing anchors, exclusivity
preserved (desk items stay desk-exclusive), pool widenings batched with a
version note because seeded draws shift. Thin-pool fills state old → new
counts per key.

## Code pattern

Content work is authored, not generated, but the accounting is code:

```python
def coverage(rows, key, universe):
    counts = Counter(r[key] for r in rows if r.get(key))
    return {k: counts.get(k, 0) for k in universe}  # zeros are the work order

def assert_fill(rows, before_empty, field):
    after_empty = sum(1 for r in rows if not r.get(field))
    assert after_empty == 0, f"{field}: {before_empty} -> {after_empty}"
    names = [r["name"].casefold() for r in rows]
    assert len(names) == len(set(names)), "duplicate name introduced"
```

For identity regeneration, reimplement the compiler's deterministic draw
(field-keyed hash over catalog pools) in a scratch script; never execute repo
code to obtain a name, and never hand-pick one the generator would not produce.

## Pitfalls observed

- Faction-default placement overfilled a capped secret house. Lore caps win.
- New story cases were unreachable until environment inference learned their
  keys. Authoring and reachability ship together.
- Named actors failed compiler resolution until given class/faction bridges.
  Prose identity and compiler identity are separate fields; fill both.
- Duplicated `dialogue_voice` strings make distinct NPCs sound identical.
  Dedupe voices as part of roster work.
- Empty-scene factions/locations (one-NPC factions, zero-resident planets)
  starve every system that draws from seed. Coverage counts expose them.

## Handoffs

- Length declares hunger (counts, shapes, vocab); width fills and reports
  coverage. If the schema is missing, width ships spec + fixture, not rows.
- Portrait work consumes completed identity/voice rows; use
  `$sgr-portrait-art` after roster truth is settled, and record with
  `$sgr-asset-workshop`.
- Investigation hooks ([`investigation_bank.py`](investigation_bank.py)) are
  the model for small, exact, verifiable content banks: authored rows, strict
  field zip, byte-verify against the shipped asset.
