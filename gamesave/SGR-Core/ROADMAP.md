# SGR roadmap

**Baseline 1.9.1** · **Next milestone 2.0.0** · [Merge procedure](docs/merge-policy.md) · [Generation catalog](docs/SKILLS.md) · [Open pull requests](https://github.com/NathanW22/New-SGR-ChatGPT-/pulls)

Read this file from the latest main branch before planning a change. A downloaded game includes the version of the plan that shipped with it. This plan describes game development. It never authorizes new campaign events.

## Start here

[Parallel development guide](docs/parallel-development.md) · [PR summaries](https://github.com/NathanW22/New-SGR-ChatGPT-/actions) · [Live plan](https://github.com/NathanW22/New-SGR-ChatGPT-/blob/main/ROADMAP.md)

Run `python3 -B tools/roadmap.py --ready` to find planned work with shipped dependencies. Check the PR queue for an owner. Use `--task SGR-CONTEXT --json` to inspect shared code. Each PR gets an advisory impact summary in its Actions run. This also works locally with a PR snapshot. A downloaded ZIP stores the plan as of its release.

## The path to 2.0

| Release | Working foundation |
| --- | --- |
| 1.5.x | NPC and Gate compilers, persistent contacts, portraits and recorded asset recipes |
| 1.6.0 | Social memory, witness knowledge and outstanding promises |
| 1.7.0 | Advancement, loadouts and combat decisions |
| 1.8.0–1.8.1 | Faction standing, contracts, equipment registry and weighted Gate loot |
| 1.9.0 | Ship and crew, expanded roster, gear and story bank, complete cross-chat releases |
| 1.9.1 | Gate variety, location and faction guidance, automatic PR impact reports |
| 2.0.0 planned | A story director that connects existing systems at the next real player decision |

**Example of the intended experience.** A crew member recognizes a name in a port rumor. The director checks what the crew member actually heard, whether the contact can still be reached, and how much time remains on the contract. It can offer the player a chance to call, investigate, bargain or keep moving. Checking the rumor spends nothing. Choosing to travel uses the same flight quote and settlement as /ship. A missed deadline remains missed when the game moves to another chat.

## Work queue

The IDs below are stable across versions. This table drives the read-only planning command. Dependencies come first. The 2.0 items are proposed implementation steps within the planned milestone. Later items are ideas with no committed date. Existing files indicate where to start and where another branch could overlap.

| ID | Target | State | Depends on | Outcome | Existing files |
| --- | --- | --- | --- | --- | --- |
| SGR-SAVE | 1.9.0 | shipped | - | One independently loadable archive | tools/portable.py, tools/chat_entry.py, tools/campaign_save.py, tools/update_game.py, tools/backfill.py, tools/drift_check.py |
| SGR-FLIGHT | 1.9.0 | shipped | - | Crew, fuel, costs and interceptions | tools/flight.py, lib/core/flight.dart, tools/campaign_save.py, tools/flight_deck.py |
| SGR-BANK | 1.9.0 | shipped | - | Roster, all 24 faction kits and story references | lib/core/npc_compiler.dart, lib/core/npc_catalog.dart, lib/core/factions.dart, assets/seed.json, lib/core/story_bank.dart, lib/core/story_forge.dart, tools/cross_reference.py |
| SGR-WORLD | 1.9.1 | shipped | SGR-BANK | Site lore, narrator cards and Gate variety | lib/core/gate.dart, lib/core/inhabitants.dart, lib/core/narrative_context.dart, lib/core/generation.dart, assets/seed.json, tools/cross_reference.py |
| SGR-PLAN | 1.9.1 | shipped | - | Coordinate active and downstream work | ROADMAP.md, tools/roadmap.py, tools/test_roadmap.py, docs/parallel-development.md, .github/workflows/check.yml |
| SGR-CONTEXT | 2.0.0 | planned | SGR-SAVE, SGR-BANK, SGR-WORLD | Assemble a read-only scene brief | lib/core/narrative_context.dart, lib/core/story_forge.dart, tools/campaign_handoff.py, tools/social.py, tools/world_sim.py |
| SGR-PRESSURE | 2.0.0 | planned | SGR-CONTEXT, SGR-FLIGHT | Rank current opportunities and deadlines | tools/factions.py, tools/world_sim.py, tools/social.py, tools/flight.py, lib/core/story_forge.dart |
| SGR-CHOICES | 2.0.0 | planned | SGR-PRESSURE | Offer six viable actions and a write-in | lib/core/story_forge.dart, lib/core/story_bank.dart, lib/core/campaign_play.dart, tools/campaign_handoff.py |
| SGR-RESOLVE | 2.0.0 | planned | SGR-CHOICES | Settle a confirmed outcome exactly once | tools/campaign_save.py, tools/progression.py, tools/flight.py, tools/factions.py, lib/core/campaign_folder.dart |
| SGR-PARITY | 2.0.0 | planned | SGR-RESOLVE | Verify save, reload and native handoff | tools/portable.py, tools/chat_entry.py, tools/backfill.py, tools/test_handoff.py, test/campaign_folder_test.dart |
| SGR-ATLAS | later | proposed | SGR-BANK | Review remaining species and location gaps | assets/seed.json, tools/cross_reference.py, lib/core/sites.dart |
| SGR-PORTRAITS | later | proposed | SGR-PARITY | Track appearance changes across more views | tools/appearance.py, lib/core/portrait.dart, tools/seamless_contacts.py |

## What counts as done

- **SGR-SAVE** — Verify a clean extraction, replay a fixed seed and transfer another turn without a prior chat or an earlier ZIP. Always package the full game.
- **SGR-FLIGHT** — Quote, preview, intercept and settle on an isolated campaign. Confirm no duplicate wages on retry. Preserve unknown berths and empty crew.
- **SGR-BANK** — Keep named actors on stable IDs. Validate case references and equipment alongside the original class generator. Record waivers explicitly.
- **SGR-WORLD** — Check card coverage, isolate narrator knowledge, preserve existing Gate records and replay new draws at a fixed seed.
- **SGR-PLAN** — Resolve a source or installed path, show direct and downstream effects, distinguish missing PR data from an empty queue, and skip the current PR.
- **SGR-CONTEXT** — From one checkpoint produce separate host and player views. Use observed identities, not private names. Reading the same snapshot twice leaves every record unchanged. Prove it with a masked contact and a pending interception.
- **SGR-PRESSURE** — Rank unresolved decisions before deadlines, then relevant promises, faction consequences and local opportunities. Record the supporting event IDs privately. Test ties, expired offers, unavailable actors and a ship without a verified berth.
- **SGR-CHOICES** — Build six distinct legal actions and one free action. Verify costs and locations before offering them. Keep the approved layout and saved choices on reload. Test a blocked route and a free action outside the list.
- **SGR-RESOLVE** — Delegate to the existing responsible system. Use the same proposal for preview and commit. Reject stale revisions and confirm replay never repeats money, XP, travel or knowledge. Finish a pending resolution before selecting a new scene.
- **SGR-PARITY** — Run a fixed campaign through a decision, interruption, export and fresh import. Compare clock, resources, actors, known facts, pending choices and UI. Exercise both hosts and report unsupported differences. Require two consecutive migration passes without drift.
- **SGR-ATLAS** — Close a specific validator waiver with reviewed records and a regression test. Keep deliberately ambiguous identities distinct.
- **SGR-PORTRAITS** — Reuse the stored art when unchanged. A genuine appearance event must create a traceable revision without changing gameplay facts.

## Working alongside another contributor

1. Refresh main and inspect open PRs, including drafts. Search the work ID and the files you plan to touch. Offline, say which snapshot you used and recheck before merging.
2. Run `python3 -B tools/roadmap.py --files tools/flight.py tools/world_sim.py` from the source root. Use `--json` for structured results. A match signals shared code. A new file can still share a contract even if there is no match.
3. Put the work ID, base commit, intended files, interface changes and tests in the PR description. Use a draft PR to show active work when publication is authorized. Check for overlapping branches before editing the same interface. Split independent content, fixtures or adapters where practical. Do not treat a proposed feature as an existing API.
4. Reuse the campaign writer, generator IDs, asset records and original accounting rules. Never add a second truth for balances, deadlines, relationships or transit. Extend data in its owning table. Introduce a migration and fallback before retiring a field. Regenerate the installed core from source.
5. Keep the table and acceptance checks current in the same PR. Use proposed, planned, active, blocked or shipped. Describe a blocker and its PR below the table if work stalls. Keep completed IDs for downstream dependencies. Run the roadmap checker and [compatibility procedure](docs/merge-policy.md) before merging. Review the queue again after the push.

For example, a new pirate encounter belongs in the flight resolver and its tests. Return evidence and available responses to the director. A separate travel balance inside a story case would break wages and replay. A new story case can proceed in parallel by adding a roster-linked definition and a resolver fixture.
