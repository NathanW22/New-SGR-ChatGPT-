# Width skill · Audit context, tokens, and engine dependence

Use this when a system feels expensive, repetitive, or AI-burdened: narrator
prompt bloat, host record echo, AI-invented numbers, state carried in prose, or
a deep scan for polish/gaps. Nathan's rule governs the whole skill: **all
calculations, formulas, and derivatives are handled by the engine; the AI uses
the results.** If the AI disagrees, it flags; it never overrides.

This is the method behind the engine-dependence scan (sandbox narrator measured
at ~40k tokens/call, ~85% wholesale catalogues) and Batches A–C: context diet,
engine-owned inputs, and state the AI stops carrying.

## Contract

- **Input:** every AI surface (sandbox narrator, linked-folder host, external
  chat host, Dispatch), prompt builders, state projections, output contracts.
- **Output:** measured prompt anatomy, ranked items with token estimates,
  spec/fixtures/tables for the fix, validator checks that keep it fixed.
- **Never:** estimate where counting is possible; send private fields to a
  provider; trade correctness for tokens (salvage before stripping rules);
  ask the AI to compute, derive, or reverse-engineer hidden inputs from a band.

## Method

1. **Measure the prompt anatomy.** For each surface, size every component in
   chars (~tokens = chars/4): policy, lore, cards, catalogues, seed excerpts,
   state blocks, history, format instructions, examples. Separate static
   (cacheable prefix) from per-turn, and local from wholesale.
2. **Find the catalogue dump.** Full tables sent verbatim every turn are the
   usual cliff: all NPCs, all locations, all institutions. Replace with
   local-full + remote-stub/omitted selection, current-location context, and
   present-speaker card selection. Private goal/aspiration fields never leave
   the device; narrator-only locations never enter public payloads or options.
3. **Kill record echo.** Whole-record replacement output is O(history) tokens
   per turn. Typed deltas (append-event, patch-record, set-clock, move-item)
   plus compact receipts remove the echo and most truncation retries.
4. **Compress history to a ledger.** Last 2–3 prose scenes verbatim; older
   turns as engine ledger lines (action/objective/outcome, missions, promises,
   clock, custody). Drop duplicated previous-scene fields.
5. **Inventory every formula.** List what the AI computes or invents today:
   foe ratings, difficulty, fees, pay, prices, travel minutes, disposition
   deltas, bounties, debt, recovery, witnesses. For each, engine owns the
   formula via table/spec/fixture; narrator receives result + band only.
   Difficulty selection is pass/fail selection — it belongs to the engine.
6. **Give state a record type.** Relationships, quest stage, warrants, debts,
   conditions, and custody carried in prose will contradict themselves.
   Event→delta tables, stage machines, and ledgers move them to the engine;
   the narrator gets bands and one earned callback.
7. **Make output cheap to accept.** Lenient parse with salvage corpus, drop
   echoes of values the engine already knows, structured choice metadata so
   selection implies the delta. A markdown fence must not cost a full-price
   re-call. `flags[]` is part of the contract, max 2/turn, malformed flags
   drop individually.
8. **Spend freed budget deliberately.** Cards in the folder path, longer prose,
   dressing/bark injection: quality spend is the point of the diet, stated in
   tokens so the trade stays honest.
9. **Lock it with validator checks.** Prompt templates must not ask for
   computed values; briefs carry derived totals without formula inputs;
   selection goldens pin directory shape; secrecy surfaces checked.

## Measurement pattern

```python
def anatomy(components):  # name -> text actually assembled for one call
    rows = [(name, len(text), len(text) // 4)
            for name, text in components.items()]
    total = sum(chars for _, chars, _ in rows)
    for name, chars, tok in sorted(rows, key=lambda r: -r[1]):
        print(f"{name:<28} {chars:>8} chars  ~{tok:>6} tok  {chars/total:.0%}")
    print(f"{'TOTAL':<28} {total:>8} chars  ~{total//4:>6} tok")
```

Measure a mature campaign state, not a fresh save: history, contacts, and
records grow. Report before/after from assembled text, and label estimates as
estimates where wiring does not exist yet.

## Deep-scan variant

The same counting discipline drives polish/gap scans: inventory first (what
shipped, what is staged spec vs live wiring), then ranked items with evidence
(paths + counts), compatibility verdicts against the roadmap (build now /
pre-author fixture / defer / avoid), and batches in dependency order. Kill
stale items explicitly. Credit what is already engine-owned; the burden is
usually catalogue dumps, record echo, AI-invented inputs, and state with no
record type.

## Pitfalls observed

- Measurements from an old clone understated the dump; seed had grown and
  private fields were riding along. Re-verify prompt assembly on current main
  before building.
- Stripping policy rules before salvage exists makes malformation full-price.
  Order: lenient parse first, then diet.
- Exact-key output validation rejected the `flags[]` key. Contract and flag
  system change together or not at all.
- Opening turns had no location, hence no cards, exactly when atmosphere
  matters most. Selection rules need an opening case.
- Token savings claimed from spec alone are estimates. Say so; measure after
  wiring.

## Handoffs

- Width ships selection specs, stub schemas, delta vocabularies, anchoring
  tables, and goldens; length wires prompt assembly and commit paths.
- Narrator disagreement goes to `flags[]` → local log → user-triggered export
  → triage during development updates. Confirmed flags become validator
  checks; see [validator extension](width-validator-extension.md).
- Asset generation follows `$sgr-asset-workshop`; context work must never
  upload private sheets, raw dossiers, or campaign state to save tokens.
