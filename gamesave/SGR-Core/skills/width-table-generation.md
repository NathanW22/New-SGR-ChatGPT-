# Width skill · Compile canonical tables and conversion fixtures

Use this when a spreadsheet, authored table, or other canonical source must become
engine-shaped data: gear registry, Gate loot pools, faction desk catalogs,
consumables/crafting/material conversion fixtures, or a future table whose
receiving system does not exist yet.

This is the method behind Muse's gear registry (342 entries), 35 Gate loot
pools, faction signature catalog, and sheet-conversion fixtures. It complements
[`gear_variant.py`](gear_variant.py): that recipe drafts one compatible variant;
this skill compiles or converts a whole owning table without inventing a second
source of truth.

## Contract

- **Input:** one canonical source revision, the receiving schema or fixture
  shape, existing engine anchors, and the current name/ID universe.
- **Output:** deterministic generated table or fixture, provenance/meta, and a
  validator section. A fixture is not wiring and must not be bundled or loaded
  until the receiving code exists.
- **Never:** silently drop, renumber, rename, or merge rows; clone named canon
  items into generic pools; invent a formula in narrator-facing data; let the
  generated file become more canonical than its source.

## Method

1. **Pin the source.** Record source name, revision/hash, row counts by sheet or
   table, and extraction date/version in output metadata or the adjacent stamp.
   Assert the expected counts before transforming anything.
2. **Read the receiving surface first.** Extract slots, effects, vocabularies,
   ladders, and anchors from engine code/docs. Calibrate to shipped anchors,
   not to an aesthetically pleasing new scale. The gear ladder was
   `E2 D3 C4 B6 A9 S12`, named `+3`, because generic Lightsaber, blaster,
   armored clothing, and crate Legendary already fixed those points.
3. **Map with ordered, explicit rules.** Prefer small lookup tables and
   first-match rules over prose judgment. Keep traceability fields (`id`,
   source sheet/table, tags, lore/description) beside engine fields.
4. **Account for every row.** Kept + dropped + fixture-only must equal source.
   Name-keyed outputs need duplicate detection before construction; dropped
   duplicate IDs are recorded in metadata and remain a Nathan decision, not a
   compiler convenience.
5. **Check collisions against every live namespace.** Registry names against
   hardcoded gear, desk catalogs, kits, STOCK, story objects, and any other
   name-keyed table the output can meet. IDs are checked case-insensitively
   where the receiving system is case-insensitive.
6. **Derive pools from eligibility, not hand lists.** State rank/tier bands,
   role predicates, rarity gradients, exclusions, and weight formula in
   metadata. Named/legendary items are registry-only unless Nathan explicitly
   changes the rule.
7. **Regenerate and diff.** A provenance refresh must reproduce the prior table
   entry-for-entry, including key order where consumers or stamps depend on it;
   metadata-only diffs are named as such.
8. **Validate independently.** The validator recomputes accounting and joins
   from source and output; it does not trust compiler metadata. See
   [validator extension](width-validator-extension.md).

## Code pattern

The shipped compiler used this shape (adapted from `build_game_tables.py`; the
live successor is `tools/gear_import.py` with its pinned sheet export):

```python
BONUS_LADDER = {"E": 2, "D": 3, "C": 4, "B": 6, "A": 9, "S": 12}
NAMED_BONUS_BUMP = 3

def build_registry(items, drop_ids):
    gear, dropped = {}, []
    for it in items:
        if it["ID"] in drop_ids:
            dropped.append(it)
            continue
        tags = [t for t in it["Tags"].split("|") if t]
        named = "legendary" in tags
        entry = {
            "slot": SLOT_MAP[it["EquipSlot"]],
            "effect": effect_for(it),          # ordered token rules
            "bonus": BONUS_LADDER[it["Tier"]] + (NAMED_BONUS_BUMP if named else 0),
            "id": it["ID"], "tier": it["Tier"], "named": named,
            "tags": tags, "buff": it["Buff_Effect_Engine"],
            "lore": it["History_Lore"], "description": it["Description"],
        }
        assert it["Name"] not in gear, f"duplicate name survived: {it['Name']}"
        gear[it["Name"]] = entry
    return gear, dropped

def build_pools(gear):
    return {
        rank: {
            role: sorted(
                ({"name": name, "weight": weight_for(rank, e)}
                 for name, e in gear.items()
                 if not e["named"] and e["tier"] in BANDS[rank]
                 and role_match(role, name, e)),
                key=lambda x: (-x["weight"], x["name"]))
            for role in ROLES
        }
        for rank in RANKS
    }
```

For conversion fixtures, preserve the sheet row verbatim beside normalized
tokens. Normalization is a proposal until a receiving operation claims the
vocabulary; unresolved references stay explicitly unmapped rather than guessed.

## Validation checklist

- Source counts asserted; kept + dropped + fixture-only = source.
- Every output name/ID unique; collisions checked against live namespaces.
- Slots/effects/tiers/rarities/grades inside receiving vocabularies.
- Ladders monotonic and anchored to shipped values; named bump exact.
- Every pool non-empty, names resolve, exclusions and tier bands hold,
  weights positive integers, rarity gradient reported.
- Faction variants reachable where policy requires them; either-hand and
  two-handed flags survive compilation.
- Regeneration diff is empty or explicitly metadata-only.
- Fixtures are unbundled/unwired and validator-guarded as such.

## Pitfalls observed

- Local CSV exports went stale against Sheets; compile from the pinned
  canonical export, never from whichever copy is nearest.
- A name-keyed registry cannot hold duplicate generics. Record dropped IDs;
  do not pretend both rows shipped.
- Strict tier bands can empty high-rank pools when generic high-tier armor or
  accessories are scarce. Widen the band deliberately and let weights preserve
  the gradient; document the exception in metadata.
- Adding one pool item changes every other item's odds. Pool edits are balance
  edits, even when the item itself is unchanged.
- Corruption is provenance, never a template stat. Do not compile `aff_CRP` or
  faction-based corruption into an item row.

## Handoffs

- Length publishes schema, anchors, and hunger counts; width compiles and
  fills. If no schema exists, ship a fixture and flag the seam.
- One-off variants use [`gear_variant.py`](gear_variant.py), then re-enter this
  skill for pool/balance validation before adoption.
- Record released revisions with `$sgr-asset-workshop`; keep private campaign
  inputs out of the public table and stamp.
