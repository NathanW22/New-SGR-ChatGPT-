# Width skill · Extend the cross-reference validator

Use this whenever width adds or fills a table, fixture, pool, roster, case bank,
narrator card set, or generated output. New content without a check is a future
dangling reference with good prose.

This is the pattern behind `tools/cross_reference.py`: seed/faction/site joins,
registry and loot-pool checks, story environment/actor checks, fixture shape,
narrator-card coverage, Aegis fixture checks, context-diet goldens, and the
1.13/1.14 shipped-table sections.

## Contract

- **Input:** the owning tables, every table that joins against them, and the
  invariants Nathan or the roadmap has actually decided.
- **Output:** a presence-aware validator section, mutation evidence, and waiver
  or reviewed-record changes with reasons.
- **Gate:** 0 errors, 0 waivers unless a waiver is a deliberate reviewed
  exception. A stale waiver fails; an unused reviewed record fails.

## Method

1. **Find the joins before writing checks.** For each new row, list every ID,
   name, key, vocabulary token, file path, and prose label that must resolve
   somewhere else. The dangerous references are usually implicit: environment
   regex keys, actor bridges, crate theme names, officer placeholders, card
   selection keys, fixture references.
2. **Parse data as data.** Read JSON with duplicate-key detection. Extract
   Python literals with `ast.literal_eval`; extract Dart tables with anchored
   text patterns. Do not import game code into the validator; it must run on a
   partial branch and in CI without the engine.
3. **Make checks presence-aware.** A wholly absent table on an unmerged branch
   is skipped and reported; a half-present pair is an error. On the combined
   tree every section runs. This lets width PRs stack without false red CI.
4. **Check both directions.** References resolve, and reviewed records remain
   used. A resolved crate theme must stale its known-unresolved record; a
   removed waiver must not linger; a place label must not shadow a LOC name.
5. **Encode invariants, not snapshots of taste.** Vocabulary membership,
   accounting equality, exclusion rules, secrecy surfaces, unbundled-fixture
   guards, and result/band contracts belong in the validator. Tuning values
   belong in tables and PR descriptions unless Nathan locks them.
6. **Prefer reviewed records over waivers.** A waiver suppresses an error. A
   reviewed record (place label, seed-only species, known-unresolved theme)
   is itself checked for kind, use, and non-shadowing. Waivers are for
   deliberate exceptions with an owner and a reason.
7. **Mutation-test every section.** Break one thing at a time — bogus officer,
   duplicate JSON key, named item in a pool, missing card, secrecy leak,
   fixture drift, stale stamp — and confirm the expected check ID fails.
   A check that has never bitten is a comment.
8. **Report counts.** PR descriptions state errors/waived before and after,
   mutation count, and which tables the new section joins.

## Code pattern

```python
class Report:
    def __init__(self):
        self.errors = []    # (check, key, message)
        self.waived = []    # (check, key, message, reason)
        self.skipped = []   # check families absent on this branch

    def error(self, check, key, message):
        reason = WAIVERS.get((check, key))
        if reason:
            self.waived.append((check, key, message, reason))
        else:
            self.errors.append((check, key, message))

def _json_no_dupes(text):
    """Name-keyed tables: a duplicated key would silently overwrite."""
    dupes = []
    def hook(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                dupes.append(key)
            obj[key] = value
        return obj
    return json.loads(text, object_pairs_hook=hook), dupes

def _py_literal(src, name):
    """Extract a top-level NAME = <literal> assignment via ast."""
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == name
                for t in node.targets):
            return ast.literal_eval(node.value)
    return None
```

Section shape: read owning table, read joining table, if both absent record a
skip, if exactly one present error, otherwise check joins/vocabulary/accounting
and append errors with stable `(check, key)` pairs.

## What to check, by surface

- **Seed/roster:** IDs unique, faction/location joins, no empty required
  fields, duplicate names, placeholder strings, species reviewed or catalogued.
- **Gear/pools/catalogs:** accounting vs source, collisions, slot/effect
  vocabulary, ladder anchors, named exclusions, pool bands/weights, STOCK and
  kit names resolve, desk exclusivity.
- **Story:** case schema, locks registered, environment inference reaches every
  case at its authored locations, actor class/faction resolves in the compiler,
  places resolve or carry reviewed labels.
- **Fixtures:** shape, references, token grammar, excluded fields stay excluded
  (relic label/CRP), unbundled guard, provenance stamp matches pinned input.
- **Narrator/context:** card coverage for every faction/location, selection
  wiring present, secrecy surfaces intact, prompt templates never ask the AI
  for computed values, briefs carry derived totals without formula inputs.
- **Docs:** counts and stamps match owning tables; generated catalogs match
  their generator output byte-for-byte.

## Pitfalls observed

- A tool-output filter once rendered “Bearer seal” as a redacted placeholder.
  Verify alarming strings in the source bytes before reporting them.
- Story cases shipped unreachable because `environment()` still mapped only the
  original six cases. Reachability is a validator check, not a playtest hope.
- Exact-key narrator contracts can reject `flags[]`. Contract changes and flag
  emission must be checked together.
- Waivers accumulate silently. Every waiver needs a reason, and stale-waiver
  failure is what makes the count trend to zero.
- Checking only the new table misses the join that breaks. Always check the
  consumer's keys against the owning table.

## Handoffs

- Length ships a system; width adds its validator section in the same or the
  next PR, before filling content at scale.
- Confirmed narrator flags become validator checks or regression fixtures named
  for the flag ID, so the same dispute cannot recur silently.
- Drift checks (`tools/drift_check.py`) guard copies and fingerprints; this
  validator guards meaning. Both gates run.
