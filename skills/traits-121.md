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
| Traits | 30 | 72 | 12 backgrounds, 12 aptitudes, 12 burdens, 12 learned, 24 milestones |
| Background bundles | 4 | 12 | Civilian, trade, field, relief, intelligence and diplomacy coverage. Include unaffiliated work. |
| Efficiency rules | 16 | 48 | 24 single and 24 paired. Cover all three units. |
| Incident links | 4 | All live IDs | Do not activate provisional event rows. |
| Evidence scenarios | 0 dedicated rows | 36 | 12 qualifying, 12 near misses, 12 disallowed or replayed. Include correction, time skip, transfer and a locked role. |

Use TR0031, BG0005 and EF0017 onward after checking main for collisions. Baseline counts are fixed for this handoff. Report actual deltas and missing examples. Add one negative mutation per novel rule family. No new verbs, live grants, mandatory creation budget, UI edits or changes to old character sheets. Escalate missing seams with reproducible examples.
