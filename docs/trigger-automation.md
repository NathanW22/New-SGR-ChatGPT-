# Trigger automation (A-036)

Nathan's directive (2026-12-30): scripts that run automatically from
game engine triggers to provide stability and efficiency. Width
supplies the scripts, registry, goldens and validator; engine hook
wiring is ChatGPT LENGTH.

## Contract

Every automation in `tools/trigger_automation.py` is:

- **Pure** — state dict in, result dict out; no file/network/clock/
  unseeded-random access. Determinism comes from explicit seeds.
- **Idempotent** — same input, same output; unique-loot draws carry
  a `draw_id` so a retry after a crash never double-draws; ticks
  take elapsed time as input, never a wall clock.
- **Flag-never-block** — malformed input yields a safe default plus
  a `flags` list in narrator-flag shape. Gameplay complies now; the
  flag is investigated later (docs/narrator-flags.md).
- **Engine-calculates** — numbers come from declared tables
  (accord.heat.v1 bands, A-026 corruption stages); the narrator
  receives results, not formulas.

## Registry

| Automation | Trigger | Mode | Gain |
|---|---|---|---|
| `save_integrity` | save load | sync | orphan/schema breakage caught at load with quarantine report, not mid-scene |
| `equip_recompute` | equip change | sync | set/attunement/armor-stack summed once per equip; narrator never adds bonuses |
| `corruption_tick` | corruption change | sync | stage/portrait/reaction/aura in one pass; unwitnessed gain refused |
| `heat_tick` | time advance | sync | decay/band/notoriety conversion from the heat table |
| `unique_loot_draw` | gate loot draw | sync | unique items draw once per save; retries free |
| `board_refresh` | day rollover | async | contract/vendor expiry + deterministic rotation |
| `context_assemble` | narrator call | sync | tag-matched cards on a token budget instead of catalogue resend (golden: 5,440 → 290 tokens) |
| `flag_bundle` | scene end | async | flag dedupe + cap before export; overflow counted |
| `telemetry_aggregate` | session end | async | payout/win-rate balance review without raw logs |
| `trait_flaw_offer` | habit threshold | async | earned-flaw offers from habit counts, decline cooldown enforced |

## Rejected candidates

Registry/pools regen (`gear_import.py` owns it), doc stamp sweep
(validator owns it), gate spawn (`generate.dart` owns it), career
rank-up (engine progression owns it), standalone NPC reaction queue
(folded into tick outputs), stale-branch hygiene (not a game
trigger), pin drift (`drift_check.py` owns it). Full reasons in the
fixture `rejected` list.

## Live boundary in 1.20.4

The public event engine calls the stable selection routine on campaign turns. Incidents record their own pinned result and never issue a loot grant. Ten automation contracts are rehearsals with 22 golden examples. Heat decay requires both broken sight and positive outside-radius evidence. Missing radius evidence preserves heat and flags review. A unique draw candidate returns a replacement ledger with inventory and receipts keyed by draw ID. Never apply the candidate to the live Gate inventory. The folder updater and native schema checks retain their existing authority.

## Proposed adapters for later releases

1. Call sync automations inside the committing transaction; persist
   result fields, surface `flags` into the narrator-flag store.
2. Queue async automations after commit; results apply at next
   scene/day boundary, never mid-narration.
3. `unique_loot_draw` persists a draw-ID to item receipt atomically with the inventory
   with the save; `save_integrity` runs before any other load step
   and quarantines orphans instead of deleting them.
4. `context_assemble` output replaces catalogue resend in the
   narrator brief; budget is a tuning value for Nathan.

Acceptance: validator 0/0 with fixture present,
`trigger_automation.py --check` 0 errors, 10 mutation tests bite.
