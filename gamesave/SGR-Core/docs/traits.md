# Living traits · 1.21 development contract

The original 1.20.2 design follows. [Version 1.20.3](pursuits.md) supersedes the preview-only rules for public intervention minutes and local NPC verification. Other proposals still run as exercises. This is the first integration with confirmed attendance, impressions, public events, player checks and NPC careers. No new saved field, cost, command on the player's behalf or change to the character creation screen. The narrator can use a private cue. Only the owning engine may authorize actions, apply costs or advance the clock.

## Try the same scene three ways

Run `python3 -B SGR.py traits demo` from the extracted game. The porter at the lift has the same memory in every run. The first report brings doubt. A second witness makes the danger credible. In one version the porter has worked in evidence processing. He wants the original recording. In another he has trained in evacuation and watches the slowest person in the crowd. A scout with a reason to follow and an open route watches the exit. A correction takes effect when it arrives. Nothing orders an attack. These are alternate histories in an exercise, never additions to the campaign.

| Command after python3 -B SGR.py | Reads | Result |
| --- | --- | --- |
| traits check | Installed bank | Revision digest and counts |
| traits progress | Validated player checkpoint | Earned milestones and the next requirements |
| traits progress --host NPC_ID | Verified career ledger | One NPC's private milestones |
| traits efficiencies | Available public interventions | Original minutes and comparison quotes |
| traits draft | JSON on stdin | Reproducible NPC proposal respecting locks |
| traits preview | JSON on stdin | Ranked legal options and at most two private cues |
| traits quote | JSON on stdin | Bounded estimate from an original cost |
| spotlight --host "intent" NPC_ID | Confirmed scene, private impression and career | At most one relevant earned approach per eligible participant |

Examples in the extracted game are under `gamesave/SGR-Core/examples/`. Use trait_draft.json with draft, trait_lab.json or trait_milestone.json with preview and trait_quote.json with quote. The four input examples are simulations. They are never a way to submit receipts or award a trait. No simulations can write to the campaign. The lab accepts normalized lowercase actor tokens. Use the actual stored ID for the host progress command.

## What a trait means

* Backgrounds describe training. They grant a named bundle, with no automatic inference from gender, species, faction, alignment or outfit. Do not infer a canon character's history. An existing character gets no selected or background trait from this upgrade.
* Aptitudes, burdens and mixed effects describe tradeoffs. Free creation is the default. The optional balanced exercise starts with two trait points and credits at most two more for burdens. This has no interaction with attribute points, perks, AP, XP or the level cap. A locked pick cannot be dropped to solve a draft.
* Context activates an effect. A companion can suppress a reaction to enclosed spaces without permanently curing it. Several successes under identical conditions do not establish general mastery. A change in credibility or a new room is not a change in personality.
* Learned traits use an ordered evidence stream. Each actor, event type and objective earns credit once. Each rule earns at most one mark per day. Repeated receipts are idempotent. A changed receipt fails. Conflicts keep existing traits intact. Recovery does not retrospectively award its opposite. A later qualifying event is needed. Retirement is one way in this draft.
* Milestones are a read-only view of demonstrated play. The highest qualifying stage replaces earlier stages in the same path. Multiple requirements on one stage must all be met. The stage changes available approaches without forcing the character to accept one.

### Evidence and example tuning

The player adapter matches each successful check to positive XP for the same action, domain and objective. It deduplicates action IDs and normalized objectives. Public interventions require a matching result event and helped action. Practice, failures and chatter cannot be relabeled successful work. NPC project counts come from journeys and completed commissions must match the worker. Do not feed legacy personality strings, anecdotes, freeform backstories or rumor text into thresholds.

| Example evidence | Earned | Where it matters |
| --- | --- | --- |
| Three engineering successes | Fault reader | Diagnose a confirmed fault |
| Eight engineering successes | Contingency planner | Replaces Fault reader and improves planning |
| Three engineering and three social successes | Field arbitrator | Negotiate a repair and combine with engineering under pressure |
| Three different completed public interventions | First responder | Protect people during a verified incident |
| Three NPC intelligence projects | Independent sources | Question an uncertain report in the present scene |
| Three distinct protection outcomes on three days in the exercise | Rear guard | Protect a partner at the cost of an easy retreat |

A 20-minute repair under a deadline falls to 16 with Contingency planner. Field arbitrator qualifies for a further saving of one minute on the same original quote. The engine keeps the strongest single method and one eligible pair per unit, then caps the sum at 25 percent and rounds savings down. Preserve the owning system's protected minimum. A one-minute job stays one minute. No banked fractions or chained discounts. The same logic handles effort and materials in exercises. It never discounts unique items, credentials, cooldowns, currency, Force costs, XP or relationship consequences. Use the offered public response time when committing in 1.20.3.

## Interface and migration

The sole authoring surface is [the card bank](../skills/trait_cards_121.json). See [the handoff](../skills/traits-121.md). Order-independent IDs and strict shapes protect content loading. The milestone and scene projections are derived from verified records. They do not copy hidden history into a public menu. Host-only annotations describe possibilities, not facts or dialogue. Never forward the audit, weights, receipt IDs or NPC traits into public narration. Narrator disagreement uses the existing flags inbox.

The published bank is pinned for the release. Lab selections reject a different digest. The old version stays in the workshop. No save migration is necessary for this release. Before permanent grants, persist the bank revision, action receipt and source on the same transaction as the outcome. Keep legacy snapshots readable and backfill from matching receipts only. Migrate or retain the old bank before changing a shipped ID. Preserve the same behavior on the portable and linked hosts and reject a stale quote if time, equipment or evidence changes.

### Remaining 1.21 integration

1. Connect competent witnesses and motivated investigators to route availability and duty windows. No pursuit from an accusation alone. A contested report should support investigation or disengagement. Missing route, inactive actor or expired lead prevents travel.
2. Connect resolved opportunities to the authoritative commit and both hosts. Recheck every cost floor and legal action. Give players a preview, room to decline and a visible outcome on settlement.
3. Measure frequency and opportunity cost across routes, occupations and play styles. Compare early benefits with long-run value. Track meaningful tradeoffs, easy credit, blocked combinations, redundant rewards and the impact of temporary conditions. A scene cue must earn its space.

All tuning here is provisional. Nathan owns final balance and scope.

## Travel · 1.21.0

EF0049 through EF0051 bring the bank to 51 efficiency rules. Three completed flight projects unlock Transfer timing. Seven unlock Connection specialist. Three settled contracts plus the first flight stage enable Working passage. The [travel resolver](transit.md) pins the best method and compatible pair before departure.
