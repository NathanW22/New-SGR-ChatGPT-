# Trait content handoff · D-014

Muse owns expansion of [trait_cards_121.json](trait_cards_121.json). ChatGPT owns [the resolver](../tools/trait_lab.py), interfaces, migration and settlement. Nathan owns canon and tuning. Read [the play contract](../docs/traits.md) before adding rows.

## Reproduce the bank

Run from the source root, or from gamesave/SGR-Core in a complete archive.

```sh
python3 -B skills/trait_bank_121.py
python3 -B skills/trait_bank_121.py --verify
python3 -B tools/trait_lab.py demo
python3 -B tools/trait_lab.py preview <examples/trait_milestone.json
python3 -B tools/trait_lab.py quote <examples/trait_quote.json
PYTHONPATH=tools python3 -B -m unittest test_trait_lab
python3 -B tools/cross_reference.py
```

The compiler reads every row. It rejects extra fields and duplicate keys. Submit source, regenerated fixture, test cases and coverage counts in one PR. The frozen release recipe archives the compiler, source cards, runtime resolver, input examples and exact output bytes. New revision names are lowercase tokens. Preserve all prior IDs and published workshop outputs. Never hand-edit generated JSON.

## Data contract sgr.traits.v1

| Table | Stable ID | Shape |
| --- | --- | --- |
| traits | TR plus four digits | id, label, source, cost, group, tags, effects, learn, retire, milestone |
| backgrounds | BG plus four digits | id, label, grants array of one to three background IDs from the trait table |
| efficiencies | EF plus four digits | id, label, requires array of one or two trait IDs, action, unit, percent, when, unless |
| incidents | Existing PE plus three digits | id, context, action. Every live public template has one link. |

Use the resolver constants for the exact vocabulary. Tags are lowercase pipe-separated tokens. Empty group means no exclusion. Otherwise a group is exclusive across selected and earned cards. Aptitudes cost 1–3, burdens credit 1–2, all other cards have zero cost. Every burden needs a real disadvantage. A background card must be granted by an existing bundle. No direct points for redundant drawbacks.

Each effect has action, when, unless, step and cue. All when tags must be present. Any unless tag suspends it. Use step +1 or −1. Keep cues short, conditional and free of numbers, hidden knowledge, player action, player speech and named characters. Each rule needs a matching, nonmatching and counterexample scene. One cue cannot assert that an actor has actually moved, met anyone or made an attack.

Use null for unused learn, retire and milestone fields. Learned rules require event and days. Retirement is allowed on burdens and learned traits. Milestones take path, role, stage and needs. Stages start at one without gaps. Keep each prior requirement at least as strong and increase at least one. A new tier replaces its predecessor, so provide an efficiency for each qualifying tier. Avoid granting a mechanical equivalent of an existing perk.

Efficiency rule units are minutes, effort and materials. Single methods allow 1–20 percent and pairs allow 1–10. Never combine mutually exclusive cards, different roles or two stages of one path. Use only real combinations. No effect or receipt is itself a permission. Propose missing evidence types as separate fixtures with issuing subsystem and rejection examples.

## Coverage target for 1.21

| Surface | Now | Target | Acceptance |
| --- | ---: | ---: | --- |
| Traits | 72 | 72 | 12 backgrounds, 12 aptitudes, 12 burdens, 12 learned, 24 milestones |
| Background bundles | 12 | 12 | Civilian, trade, field, relief, intelligence and diplomacy coverage. Include unaffiliated work. |
| Efficiency rules | 48 | 48 | 24 single and 24 paired. Cover all three units. |
| Incident links | 4 | All live IDs | Do not activate provisional event rows. |
| Evidence scenarios | 36 | 36 | 12 qualifying, 12 near misses, 12 disallowed or replayed. Include correction, time skip, transfer and a locked role. |

Use TR0073, BG0013 and EF0049 onward after checking main for collisions. Baseline counts are fixed for this handoff. Report actual deltas and missing examples. Add one negative mutation per novel rule family. No new verbs, live grants, mandatory creation budget, UI edits or changes to old character sheets. Escalate missing seams with reproducible examples.

## Integration review · 1.20.3

The bank is now pilot_b1. All prior IDs are retained. Use composure_drill and field_treatment for the two specialized learned traits. Generic training alone cannot teach both. Pursuit discounts assume danger on an independently authorized route. A quote cannot authorize pursuit. Higher milestones retain prior methods within one role and path. Only the strongest single and strongest pair can contribute.

Validate with test_trait_lab, test_pursuits and test_cross_reference. Replay the matrix in the file campaign. The old pilot_a recipe remains archived. Never pass a draft with a stale bank pin to the new bank.

Travel mapping in 1.21.0 uses EF0049–EF0051 in trait_cards_121.json. Run the existing compiler and its --verify check. Replay test_transit for eligibility, time, holds and interruption. The route resolver accepts established access only.
